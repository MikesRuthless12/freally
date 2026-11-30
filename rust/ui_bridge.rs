//! The Rust half of the animated-UI bridge (the TS half is `fx/bridge.ts`).
//!
//! The page posts to `/__rpc` (the same custom-protocol transport Freally MIDI
//! Master uses). Four commands make every knob, orb and pad work:
//!
//! - `param_begin {id}` / `param_set {id, value}` / `param_end {id}` - a real
//!   host gesture, so automation records cleanly and the DAW's undo is right.
//! - `ui_frame {ids}` - one ~30 Hz poll returning every param the page draws
//!   (knob position AND host-modulated value) plus the audio meters.
//!
//! ⛔ These run on the GUI thread (the webview calls the custom-protocol handler
//! there), which is exactly where nih-plug wants `ParamSetter` calls. They need
//! the editor's `GuiContext`, which is why the vendored nih_plug_webview hands
//! it to the protocol handler (see 16-Wiring-to-Rust.md).
use nih_plug::prelude::*;
use serde_json::{json, Map, Value};
use std::sync::atomic::Ordering;

/// Parameters the animated controls drive. Keep the `#[id]`s stable forever:
/// hosts store automation by id.
#[derive(Params)]
pub struct FxParams {
    /// The Scorch-style orb.
    #[id = "chaos"]
    pub chaos: FloatParam,
    /// The Vanish-style gear knob.
    #[id = "wash"]
    pub wash: FloatParam,
    /// The Roam-style room: across (pan) and depth (distance).
    #[id = "pos_x"]
    pub pos_x: FloatParam,
    #[id = "pos_z"]
    pub pos_z: FloatParam,
}

fn unit_param(name: &str, default: f32) -> FloatParam {
    FloatParam::new(name, default, FloatRange::Linear { min: 0.0, max: 1.0 })
        // the DSP sees a smoothed value; the UI draws the raw one (and its own easing)
        .with_smoother(SmoothingStyle::Linear(30.0))
        .with_unit(" %")
        .with_value_to_string(formatters::v2s_f32_percentage(0))
        .with_string_to_value(formatters::s2v_f32_percentage())
}

impl Default for FxParams {
    fn default() -> Self {
        Self {
            chaos: unit_param("Chaos", 0.25),
            wash: unit_param("Wash", 0.5),
            pos_x: unit_param("Position X", 0.5),
            pos_z: unit_param("Position Depth", 0.35),
        }
    }
}

impl FxParams {
    /// id -> param. A plain match keeps this safe code (no raw `ParamPtr`), which
    /// matters in crates that `deny(unsafe_code)` like Freally Unloop.
    pub fn by_id(&self, id: &str) -> Option<&FloatParam> {
        match id {
            "chaos" => Some(&self.chaos),
            "wash" => Some(&self.wash),
            "pos_x" => Some(&self.pos_x),
            "pos_z" => Some(&self.pos_z),
            _ => None,
        }
    }
}

/// Lock-free values the audio thread publishes for the UI to draw.
#[derive(Default)]
pub struct Meters {
    /// Post-FX peak of the last block, linear 0..1+.
    pub out_peak: AtomicF32,
}

impl Meters {
    /// Audio thread: call once per block. No locks, no allocation.
    pub fn publish(&self, buffer: &Buffer) {
        let mut peak = 0.0f32;
        for channel in buffer.as_slice_immutable() {
            for s in channel.iter() {
                peak = peak.max(s.abs());
            }
        }
        // fast attack, slow release, so a meter reads well at a 30 Hz poll
        let old = self.out_peak.load(Ordering::Relaxed);
        let next = if peak > old { peak } else { old * 0.92 + peak * 0.08 };
        self.out_peak.store(next, Ordering::Relaxed);
    }
}

/// Answer one of the four UI commands, or `None` if it is not ours (so the
/// product's own dispatcher can handle it).
pub fn handle(command: &str, args: &Value, params: &FxParams, meters: &Meters, gui: &dyn GuiContext) -> Option<Result<Value, String>> {
    let setter = ParamSetter::new(gui);
    let id = args.get("id").and_then(Value::as_str).unwrap_or_default();
    match command {
        "param_begin" | "param_set" | "param_end" => {
            let Some(p) = params.by_id(id) else {
                return Some(Err(format!("no parameter called `{id}`")));
            };
            match command {
                "param_begin" => setter.begin_set_parameter(p),
                "param_end" => setter.end_set_parameter(p),
                _ => {
                    let v = args.get("value").and_then(Value::as_f64).unwrap_or(0.0) as f32;
                    setter.set_parameter_normalized(p, v.clamp(0.0, 1.0));
                }
            }
            Some(Ok(Value::Null))
        }
        "ui_frame" => {
            let mut out = Map::new();
            let ids: Vec<&str> = args
                .get("ids")
                .and_then(Value::as_array)
                .map(|a| a.iter().filter_map(Value::as_str).collect())
                .unwrap_or_default();
            for id in ids {
                if let Some(p) = params.by_id(id) {
                    out.insert(
                        id.to_owned(),
                        json!({ "value": p.unmodulated_normalized_value(), "modulated": p.modulated_normalized_value() }),
                    );
                }
            }
            Some(Ok(json!({ "params": out, "meters": { "out": meters.out_peak.load(Ordering::Relaxed).min(1.0) } })))
        }
        _ => None,
    }
}

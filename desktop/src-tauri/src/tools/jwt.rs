use base64::{
    alphabet,
    engine::{
        general_purpose::{GeneralPurpose, GeneralPurposeConfig},
        DecodePaddingMode,
    },
    Engine,
};
use chrono::{DateTime, Utc};
use serde::Deserialize;
use serde_json::{json, Map, Value};

#[derive(Deserialize)]
pub struct Input {
    token: String,
}

fn decode(part: &str, label: &str) -> Result<Value, String> {
    let engine = GeneralPurpose::new(
        &alphabet::URL_SAFE,
        GeneralPurposeConfig::new().with_decode_padding_mode(DecodePaddingMode::Indifferent),
    );
    let bytes = engine
        .decode(part)
        .map_err(|_| format!("The JWT {label} is not valid Base64url."))?;
    let value: Value = serde_json::from_slice(&bytes)
        .map_err(|_| format!("The JWT {label} is not valid JSON."))?;
    if !value.is_object() {
        return Err(format!("The JWT {label} must be a JSON object."));
    }
    Ok(value)
}

pub fn run(input: Input) -> Result<Value, String> {
    if input.token.len() > 262_144 {
        return Err("Use a JWT smaller than 256 KiB.".into());
    }
    let token = input.token.trim();
    let parts: Vec<_> = token.split('.').collect();
    if parts.len() != 3 || parts[0].is_empty() || parts[1].is_empty() {
        return Err("Expected a JWT with three parts: header.payload.signature.".into());
    }
    let header = decode(parts[0], "header")?;
    let payload = decode(parts[1], "payload")?;
    let now = Utc::now().timestamp() as f64;
    let mut time_claims = Map::new();
    for name in ["exp", "iat", "nbf"] {
        if let Some(value) = payload.get(name).and_then(Value::as_f64) {
            let formatted = if value >= i64::MIN as f64 && value < i64::MAX as f64 {
                DateTime::from_timestamp(value.floor() as i64, 0).map(|d| d.to_rfc3339())
            } else {
                None
            };
            time_claims.insert(name.into(), json!({ "value": value, "utc": formatted }));
        }
    }
    let status = if payload
        .get("exp")
        .and_then(Value::as_f64)
        .is_some_and(|exp| now >= exp)
    {
        "Expired"
    } else if payload
        .get("nbf")
        .and_then(Value::as_f64)
        .is_some_and(|nbf| now < nbf)
    {
        "Not yet valid"
    } else if payload.get("exp").and_then(Value::as_f64).is_some() {
        "Not expired"
    } else {
        "No numeric expiration"
    };
    Ok(json!({
        "header": header, "payload": payload, "signature": parts[2],
        "time_claims": time_claims, "status": status, "signature_verified": false,
    }))
}

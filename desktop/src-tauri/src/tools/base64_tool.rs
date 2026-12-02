use base64::{
    alphabet,
    engine::{
        general_purpose::{GeneralPurpose, GeneralPurposeConfig},
        DecodePaddingMode,
    },
    Engine,
};
use serde::Deserialize;
use serde_json::{json, Value};

#[derive(Deserialize)]
pub struct Input {
    text: String,
    mode: String,
    variant: String,
}

pub fn run(input: Input) -> Result<Value, String> {
    super::check_text(&input.text)?;
    let alphabet = match input.variant.as_str() {
        "standard" => &alphabet::STANDARD,
        "urlsafe" => &alphabet::URL_SAFE,
        _ => return Err("Choose standard or URL-safe Base64.".into()),
    };
    let engine = GeneralPurpose::new(
        alphabet,
        GeneralPurposeConfig::new().with_decode_padding_mode(DecodePaddingMode::Indifferent),
    );
    let result = match input.mode.as_str() {
        "encode" => engine.encode(input.text.as_bytes()),
        "decode" => {
            let compact: String = input
                .text
                .chars()
                .filter(|c| !c.is_ascii_whitespace())
                .collect();
            let bytes = engine.decode(compact).map_err(|_| {
                "Invalid Base64 for the selected alphabet. Check the input and padding."
            })?;
            String::from_utf8(bytes).map_err(|_| {
                "Decoded bytes are not UTF-8 text. Binary decoding is not included in this PoC."
            })?
        }
        _ => return Err("Choose encode or decode.".into()),
    };
    Ok(json!({ "result": result, "mode": input.mode, "variant": input.variant }))
}

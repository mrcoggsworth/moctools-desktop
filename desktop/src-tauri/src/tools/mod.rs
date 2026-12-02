//! Local tool engine. This module has no dependency on Tauri or the interface.
mod base64_tool;
mod hashing;
mod jwt;
mod passwords;
mod regex_tool;

use serde::de::DeserializeOwned;
use serde_json::Value;

pub const TOOL_IDS: [&str; 5] = [
    "base64",
    "hash-generator",
    "jwt-decoder",
    "password-generator",
    "regex-tester",
];
pub const MAX_INPUT_BYTES: usize = 1_048_576;

pub fn execute(tool: &str, input: Value) -> Result<Value, String> {
    if !TOOL_IDS.contains(&tool) {
        return Err("This tool is not available in the desktop PoC.".into());
    }
    if serde_json::to_vec(&input)
        .map_err(|_| "Invalid input.")?
        .len()
        > MAX_INPUT_BYTES + 8192
    {
        return Err("Input is too large. Use up to 1 MiB of text.".into());
    }
    match tool {
        "base64" => base64_tool::run(parse(input)?),
        "hash-generator" => hashing::run(parse(input)?),
        "jwt-decoder" => jwt::run(parse(input)?),
        "password-generator" => passwords::run(parse(input)?),
        "regex-tester" => regex_tool::run(parse(input)?),
        _ => unreachable!(),
    }
}

fn parse<T: DeserializeOwned>(input: Value) -> Result<T, String> {
    serde_json::from_value(input).map_err(|e| format!("Check the tool options: {e}"))
}

fn check_text(text: &str) -> Result<(), String> {
    if text.len() > MAX_INPUT_BYTES {
        return Err("Input is too large. Use up to 1 MiB of text.".into());
    }
    Ok(())
}

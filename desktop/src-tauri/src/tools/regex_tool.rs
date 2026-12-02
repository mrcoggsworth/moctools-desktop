use regex::{Regex, RegexBuilder};
use serde::Deserialize;
use serde_json::{json, Map, Value};

#[derive(Deserialize)]
pub struct Input {
    pattern: String,
    text: String,
    flags: Vec<String>,
}

fn compile(pattern: &str, flags: &[String]) -> Result<Regex, String> {
    let mut builder = RegexBuilder::new(pattern);
    builder
        .size_limit(2 * 1024 * 1024)
        .dfa_size_limit(4 * 1024 * 1024)
        .nest_limit(100);
    for flag in flags {
        match flag.as_str() {
            "i" => {
                builder.case_insensitive(true);
            }
            "m" => {
                builder.multi_line(true);
            }
            "s" => {
                builder.dot_matches_new_line(true);
            }
            "x" => {
                builder.ignore_whitespace(true);
            }
            _ => {
                return Err(format!(
                    "Unsupported flag {flag}. Available flags: i, m, s, x."
                ))
            }
        }
    }
    builder
        .build()
        .map_err(|e| format!("Check your pattern: {e}"))
}

pub fn run(input: Input) -> Result<Value, String> {
    super::check_text(&input.text)?;
    if input.pattern.is_empty() {
        return Err("Enter a regular expression.".into());
    }
    if input.pattern.len() > 4096 {
        return Err("Use a pattern smaller than 4 KiB.".into());
    }
    let re = compile(&input.pattern, &input.flags)?;
    let mut matches = Vec::new();
    let mut truncated = false;
    for captures in re.captures_iter(&input.text).take(1001) {
        if matches.len() == 1000 {
            truncated = true;
            break;
        }
        let m = captures.get(0).ok_or("Could not read match.")?;
        let mut named = Map::new();
        for name in re.capture_names().flatten() {
            named.insert(
                name.into(),
                captures
                    .name(name)
                    .map(|m| json!(m.as_str()))
                    .unwrap_or(Value::Null),
            );
        }
        let groups: Vec<_> = captures
            .iter()
            .skip(1)
            .map(|m| m.map(|m| m.as_str()))
            .collect();
        matches.push(json!({
            "match": m.as_str(),
            "start": input.text[..m.start()].encode_utf16().count(),
            "end": input.text[..m.end()].encode_utf16().count(),
            "groups": groups, "named": named,
        }));
    }
    // The newline terminates any trailing verbose-mode comment. Enabling x at
    // the end makes that newline insignificant for ordinary patterns as well.
    let full =
        compile(&format!("\\A(?:{}(?x)\n)\\z", input.pattern), &input.flags)?.is_match(&input.text);
    Ok(
        json!({ "matches": matches, "match_count": matches.len(), "truncated": truncated, "is_full_match": full, "engine": "Rust regex" }),
    )
}

use serde::Deserialize;
use serde_json::{json, Value};

#[derive(Deserialize)]
pub struct Input {
    length: usize,
    count: usize,
    use_upper: bool,
    use_lower: bool,
    use_digits: bool,
    use_symbols: bool,
    exclude_ambiguous: bool,
}

// Rejection sampling avoids modulo bias when selecting from a character pool.
fn random_index(size: usize) -> Result<usize, String> {
    let boundary = 256 - (256 % size);
    loop {
        let mut byte = [0_u8];
        getrandom::fill(&mut byte).map_err(|_| "OS randomness is unavailable. Try again.")?;
        if (byte[0] as usize) < boundary {
            return Ok(byte[0] as usize % size);
        }
    }
}

pub fn run(input: Input) -> Result<Value, String> {
    if !(8..=128).contains(&input.length) {
        return Err("Password length must be between 8 and 128.".into());
    }
    if !(1..=20).contains(&input.count) {
        return Err("Generate between 1 and 20 passwords at a time.".into());
    }
    let choices = [
        (input.use_upper, "ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
        (input.use_lower, "abcdefghijklmnopqrstuvwxyz"),
        (input.use_digits, "0123456789"),
        (input.use_symbols, "!@#$%^&*()-_=+[]{}|;:,.<>?"),
    ];
    let pools: Vec<Vec<u8>> = choices
        .iter()
        .filter(|(enabled, _)| *enabled)
        .map(|(_, pool)| {
            pool.bytes()
                .filter(|c| !input.exclude_ambiguous || !b"IOilo01".contains(c))
                .collect()
        })
        .collect();
    if pools.is_empty() {
        return Err("Select at least one character set.".into());
    }
    let all: Vec<u8> = pools.iter().flatten().copied().collect();
    let mut passwords = Vec::with_capacity(input.count);
    for _ in 0..input.count {
        let mut bytes = Vec::with_capacity(input.length);
        for pool in &pools {
            bytes.push(pool[random_index(pool.len())?]);
        }
        while bytes.len() < input.length {
            bytes.push(all[random_index(all.len())?]);
        }
        for i in (1..bytes.len()).rev() {
            let j = random_index(i + 1)?;
            bytes.swap(i, j);
        }
        passwords.push(String::from_utf8(bytes).map_err(|_| "Could not generate password.")?);
    }
    Ok(json!({ "passwords": passwords, "charset_size": all.len(), "length": input.length }))
}

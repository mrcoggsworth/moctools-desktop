use hmac::{Hmac, Mac};
use md5::Md5;
use serde::Deserialize;
use serde_json::{json, Value};
use sha1::Sha1;
use sha2::{Digest, Sha256, Sha512};

#[derive(Deserialize)]
pub struct Input {
    text: String,
    #[serde(default)]
    hmac_key: String,
}

fn hex(bytes: impl AsRef<[u8]>) -> String {
    bytes.as_ref().iter().map(|b| format!("{b:02x}")).collect()
}

pub fn run(input: Input) -> Result<Value, String> {
    super::check_text(&input.text)?;
    let data = input.text.as_bytes();
    let key = input.hmac_key.as_bytes();
    if key.len() > 64 {
        return Err("Use a key of up to 64 UTF-8 bytes for keyed BLAKE2b. Keys are never silently truncated.".into());
    }
    let hashes = if key.is_empty() {
        json!({
            "MD5": hex(Md5::digest(data)),
            "SHA-1": hex(Sha1::digest(data)),
            "SHA-256": hex(Sha256::digest(data)),
            "SHA-512": hex(Sha512::digest(data)),
            "BLAKE2b": blake2b_simd::blake2b(data).to_hex().as_str(),
        })
    } else {
        macro_rules! keyed {
            ($algorithm:ty) => {{
                let mut mac =
                    Hmac::<$algorithm>::new_from_slice(key).map_err(|_| "Invalid HMAC key.")?;
                mac.update(data);
                hex(mac.finalize().into_bytes())
            }};
        }
        json!({
            "HMAC-MD5": keyed!(Md5),
            "HMAC-SHA-1": keyed!(Sha1),
            "HMAC-SHA-256": keyed!(Sha256),
            "HMAC-SHA-512": keyed!(Sha512),
            "Keyed BLAKE2b": blake2b_simd::Params::new().key(key).hash(data).to_hex().as_str(),
        })
    };
    Ok(json!({ "hashes": hashes, "keyed": !key.is_empty() }))
}

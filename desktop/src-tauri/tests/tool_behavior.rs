use mocktools_desktop_lib::tools::execute;
use serde_json::{json, Value};

#[test]
fn base64_handles_unicode_urlsafe_padding_and_invalid_data() {
    for variant in ["standard", "urlsafe"] {
        let input = "Analyst 🔎 café";
        let encoded = execute(
            "base64",
            json!({"mode":"encode","variant":variant,"text":input}),
        )
        .unwrap();
        let decoded = execute("base64", json!({"mode":"decode","variant":variant,"text":encoded["result"].as_str().unwrap().trim_end_matches('=')})).unwrap();
        assert_eq!(decoded["result"], input);
    }
    assert_eq!(
        execute(
            "base64",
            json!({"mode":"encode","variant":"standard","text":"hello"})
        )
        .unwrap()["result"],
        "aGVsbG8="
    );
    assert!(execute(
        "base64",
        json!({"mode":"decode","variant":"standard","text":"%%%"})
    )
    .is_err());
    assert!(execute(
        "base64",
        json!({"mode":"decode","variant":"standard","text":"/w=="})
    )
    .unwrap_err()
    .contains("UTF-8"));
}

#[test]
fn hashes_match_python_known_answer_fixtures() {
    let fixtures: Value = serde_json::from_str(include_str!("fixtures/hashes.json")).unwrap();
    for fixture in fixtures.as_array().unwrap() {
        let result = execute("hash-generator", fixture["input"].clone()).unwrap();
        assert_eq!(result["hashes"], fixture["hashes"]);
    }
    assert!(execute(
        "hash-generator",
        json!({"text":"hello","hmac_key":"x".repeat(65)})
    )
    .is_err());
}

fn token(header: Value, payload: Value) -> String {
    use base64::{engine::general_purpose::URL_SAFE_NO_PAD, Engine};
    format!(
        "{}.{}.test",
        URL_SAFE_NO_PAD.encode(header.to_string()),
        URL_SAFE_NO_PAD.encode(payload.to_string())
    )
}

#[test]
fn jwt_decoding_handles_structure_time_claims_and_never_claims_verification() {
    let expired = execute(
        "jwt-decoder",
        json!({"token":token(json!({"alg":"HS256"}), json!({"exp":1,"sub":"analyst"}))}),
    )
    .unwrap();
    assert_eq!(expired["status"], "Expired");
    assert_eq!(expired["signature_verified"], false);
    assert_eq!(
        expired["time_claims"]["exp"]["utc"],
        "1970-01-01T00:00:01+00:00"
    );
    let future = execute(
        "jwt-decoder",
        json!({"token":token(json!({"alg":"none"}), json!({"nbf":9_999_999_999_i64}))}),
    )
    .unwrap();
    assert_eq!(future["status"], "Not yet valid");
    assert!(execute("jwt-decoder", json!({"token":"a.b"})).is_err());
    assert!(execute("jwt-decoder", json!({"token":token(json!({}), json!([]))})).is_err());
    let huge = execute(
        "jwt-decoder",
        json!({"token":token(json!({}), json!({"exp":1e100}))}),
    )
    .unwrap();
    assert_eq!(huge["time_claims"]["exp"]["utc"], Value::Null);
}

#[test]
fn passwords_enforce_each_selected_pool_and_options_per_password() {
    let input = json!({"length":24,"count":20,"use_upper":true,"use_lower":true,"use_digits":true,"use_symbols":true,"exclude_ambiguous":true});
    let result = execute("password-generator", input.clone()).unwrap();
    for value in result["passwords"].as_array().unwrap() {
        let password = value.as_str().unwrap();
        assert_eq!(password.len(), 24);
        assert!(password.bytes().any(|b| b.is_ascii_uppercase()));
        assert!(password.bytes().any(|b| b.is_ascii_lowercase()));
        assert!(password.bytes().any(|b| b.is_ascii_digit()));
        assert!(password.bytes().any(|b| b.is_ascii_punctuation()));
        assert!(!password.bytes().any(|b| b"IOilo01".contains(&b)));
    }
    let mut invalid = input;
    invalid["length"] = json!(0);
    assert!(execute("password-generator", invalid).is_err());
    assert!(execute("password-generator", json!({"length":20,"count":1,"use_upper":false,"use_lower":false,"use_digits":false,"use_symbols":false,"exclude_ambiguous":false})).is_err());
}

#[test]
fn regex_offsets_are_utf16_and_capture_groups_and_flags_work() {
    let result = execute(
        "regex-tester",
        json!({"pattern":"(?P<word>café)","text":"🔎 café CAFÉ","flags":["i"]}),
    )
    .unwrap();
    assert_eq!(result["match_count"], 2);
    assert_eq!(result["matches"][0]["start"], 3);
    assert_eq!(result["matches"][0]["end"], 7);
    assert_eq!(result["matches"][0]["named"]["word"], "café");
    let full = execute(
        "regex-tester",
        json!({"pattern":"a|ab","text":"ab","flags":[]}),
    )
    .unwrap();
    assert_eq!(full["is_full_match"], true);
    assert!(execute(
        "regex-tester",
        json!({"pattern":"(?=x)","text":"x","flags":[]})
    )
    .is_err());
    assert!(execute("regex-tester", json!({"pattern":"[","text":"x","flags":[]})).is_err());
    let capped = execute(
        "regex-tester",
        json!({"pattern":"a","text":"a".repeat(1002),"flags":[]}),
    )
    .unwrap();
    assert_eq!(capped["match_count"], 1000);
    assert_eq!(capped["truncated"], true);
}

#[test]
fn regex_verbose_mode_accepts_trailing_comments_when_checking_full_match() {
    for (pattern, flags) in [
        ("foo # trailing comment", vec!["x"]),
        ("(?x)foo # trailing comment", vec![]),
        ("foo", vec![]),
    ] {
        let result = execute(
            "regex-tester",
            json!({"pattern":pattern,"text":"foo","flags":flags}),
        )
        .unwrap();
        assert_eq!(result["is_full_match"], true);
    }
}

#[test]
fn tools_reject_unknown_ids_and_oversized_inputs() {
    assert!(execute("shell", json!({})).is_err());
    assert!(execute("hash-generator", json!({"text":"a".repeat(1_048_577)})).is_err());
}

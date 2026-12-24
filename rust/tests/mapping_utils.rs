use extrator_notas_corretagem::mapping_utils::{
    generate_ticker_heuristic, normalize_description, validate_mapping,
};

#[test]
fn mapping_utilities_normalize_generate_and_validate() {
    let normalized = normalize_description("C FRACIONARIO PORTO SEGURO ON NM @# 1 48,82");
    assert!(normalized.to_uppercase().contains("PORTO SEGURO"));
    let ticker = generate_ticker_heuristic("PETROBRAS ON").unwrap();
    assert_eq!(ticker, "PETR3");
    let (ok, _) = validate_mapping("PETROBRAS ON", "PETR3");
    assert!(ok);
    let (bad, _) = validate_mapping("PETROBRAS ON", "PETR4");
    assert!(!bad);
}

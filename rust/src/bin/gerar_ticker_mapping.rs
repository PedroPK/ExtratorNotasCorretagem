fn main() {
    if let Err(error) = extrator_notas_corretagem::mapping_utils::generate_mapping(false, None) {
        eprintln!("{error}");
        std::process::exit(1);
    }
}

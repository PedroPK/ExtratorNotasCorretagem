fn main() {
    match extrator_notas_corretagem::mapping_utils::collect_descriptions(None, None) {
        Ok(items) => {
            for item in items {
                println!("{item}");
            }
        }
        Err(error) => {
            eprintln!("{error}");
            std::process::exit(1);
        }
    }
}

//! CLI da extração de notas de corretagem.

use clap::Parser;
use extrator_notas_corretagem::config::Config;
use extrator_notas_corretagem::export::export_operations;
use extrator_notas_corretagem::flags::orchestration_enabled;
use extrator_notas_corretagem::pipeline::{filter_by_ticker, process_path};
use extrator_notas_corretagem::ticker::normalize_ticker;

#[derive(Parser, Debug)]
#[command(name = "extrator", about = "Extrator de Notas de Negociação da Clear Corretora")]
struct Args {
    #[arg(short, long)]
    year: Option<i32>,
    #[arg(short, long)]
    ticker: Option<String>,
    #[arg(short, long, default_value = "name")]
    sort_by: String,
    #[arg(long)]
    orchestration: bool,
    #[arg(long)]
    no_orchestration: bool,
}

fn main() {
    let args = Args::parse();
    let config = Config::load();
    let input = config.input_folder();
    println!("Diretório de entrada: {}", input.display());

    if !input.exists() {
        eprintln!("Pasta não encontrada: {}", input.display());
        std::process::exit(1);
    }

    let explicit = if args.orchestration {
        Some(true)
    } else if args.no_orchestration {
        Some(false)
    } else {
        None
    };

    let operations = process_path(
        &config,
        &input,
        args.year,
        &args.sort_by,
        orchestration_enabled(&config, explicit),
        None,
        None,
    );
    let operations = filter_by_ticker(operations, args.ticker.as_deref());
    if operations.is_empty() {
        eprintln!("Nenhum dado foi extraído.");
        std::process::exit(0);
    }
    match export_operations(&config, &operations, None, args.ticker.as_deref()) {
        Ok(path) => println!(
            "Exportado: {} (ticker filtro: {})",
            path.display(),
            args.ticker
                .as_deref()
                .map(normalize_ticker)
                .unwrap_or_else(|| "-".to_string())
        ),
        Err(error) => {
            eprintln!("Falha ao exportar: {error}");
            std::process::exit(1);
        }
    }
}

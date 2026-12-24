use clap::Parser;

#[derive(Parser)]
struct Args {
    #[arg(long)]
    fix: bool,
    #[arg(long)]
    report: bool,
}

fn main() {
    let args = Args::parse();
    extrator_notas_corretagem::mapping_utils::sanitize_mappings(args.fix, args.report);
}

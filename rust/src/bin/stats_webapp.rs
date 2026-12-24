//! Dashboard de histórico de execuções.

use clap::Parser;
use extrator_notas_corretagem::dashboard::serve_dashboard;

#[derive(Parser, Debug)]
#[command(name = "stats_webapp", about = "Dashboard histórico de métricas")]
struct Args {
    #[arg(long, default_value = "127.0.0.1")]
    host: String,
    #[arg(long, default_value_t = 8011)]
    port: u16,
    #[arg(long)]
    no_open_browser: bool,
}

#[tokio::main]
async fn main() {
    let args = Args::parse();
    serve_dashboard(&args.host, args.port, !args.no_open_browser).await;
}

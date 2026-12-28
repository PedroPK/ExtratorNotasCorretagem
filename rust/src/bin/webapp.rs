//! Sobe a interface web de notas e dividendos.

use clap::Parser;
use extrator_notas_corretagem::readers::{serve, READER_FLAG};
use extrator_notas_corretagem::web::{serve_webapp, WebOptions};

#[derive(Parser, Debug)]
#[command(name = "webapp", about = "Frontend web do extrator")]
struct Args {
    #[arg(long, default_value = "0.0.0.0")]
    host: String,
    #[arg(long, default_value_t = 8000)]
    port: u16,
    #[arg(long)]
    open_browser: bool,
    #[arg(long)]
    no_open_browser: bool,
    #[arg(long)]
    orchestration: bool,
    #[arg(long)]
    no_orchestration: bool,
}

#[tokio::main]
async fn main() {
    // Modo leitor, oculto: fora da ajuda e das opções de quem usa.
    if std::env::args_os()
        .nth(1)
        .is_some_and(|arg| arg == READER_FLAG)
    {
        serve(std::io::stdin(), std::io::stdout());
        return;
    }
    let args = Args::parse();
    if args.orchestration {
        std::env::set_var("EXTRATOR_ORQUESTRATION", "true");
    } else if args.no_orchestration {
        std::env::set_var("EXTRATOR_ORQUESTRATION", "false");
    }
    let open_browser = if args.no_open_browser {
        false
    } else if args.open_browser {
        true
    } else {
        std::env::var("WEBAPP_E2E_DEMO").ok().as_deref() != Some("1")
    };
    serve_webapp(WebOptions {
        host: args.host,
        port: args.port,
        allow_shutdown: true,
        open_browser,
    })
    .await;
}

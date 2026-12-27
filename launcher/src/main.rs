//! `auto-calc`: zero-dependency cross-platform portable launcher for AutoCalc.
//!
//! Layout expected in the bundle directory (next to this executable):
//!   - `web/` (`index.html`, `assets/`, ...): compiled Vue production assets
//!   - `pac.at`: Atom package manifest
//!
//! Responsibilities:
//! - `--version`, `--help`, `--self-check`, `--port <N>`, `--no-open`
//! - Serves `web/` on `127.0.0.1:<port>` (zero backend daemon, zero Node/Vite needed)
//! - Opens the local desktop browser (unless `--no-open`)

use std::env;
use std::fs;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Component, Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::thread;
use std::time::Duration;

const VERSION: &str = env!("CARGO_PKG_VERSION");
const DEFAULT_PORT: u16 = 17810;

fn resolve_bundle_dir() -> Result<PathBuf, String> {
    if let Ok(explicit) = env::var("AUTO_CALC_BUNDLE_DIR") {
        let p = PathBuf::from(explicit);
        if p.join("web").join("index.html").is_file() {
            return Ok(p);
        }
    }
    let exe = env::current_exe().map_err(|e| format!("cannot locate current executable: {e}"))?;
    let exe_dir = exe
        .parent()
        .ok_or_else(|| "executable has no parent directory".to_string())?
        .to_path_buf();
    if exe_dir.join("web").join("index.html").is_file() {
        return Ok(exe_dir);
    }
    if let Ok(cwd) = env::current_dir() {
        if cwd.join("web").join("index.html").is_file() {
            return Ok(cwd);
        }
    }
    Err(format!(
        "bundle directory missing web/index.html (checked {})",
        exe_dir.display()
    ))
}

fn content_type_for(path: &Path) -> &'static str {
    match path
        .extension()
        .and_then(|e| e.to_str())
        .unwrap_or("")
        .to_ascii_lowercase()
        .as_str()
    {
        "html" | "htm" => "text/html; charset=utf-8",
        "js" | "mjs" => "application/javascript; charset=utf-8",
        "css" => "text/css; charset=utf-8",
        "json" => "application/json; charset=utf-8",
        "svg" => "image/svg+xml",
        "png" => "image/png",
        "jpg" | "jpeg" => "image/jpeg",
        "webp" => "image/webp",
        "ico" => "image/x-icon",
        "ttf" => "font/ttf",
        "woff2" => "font/woff2",
        "woff" => "font/woff",
        _ => "application/octet-stream",
    }
}

fn sanitize_rel_path(raw_path: &str) -> Option<PathBuf> {
    let clean = raw_path.split('?').next().unwrap_or(raw_path);
    let trimmed = clean.trim_start_matches('/');
    let rel = if trimmed.is_empty() {
        PathBuf::from("index.html")
    } else {
        PathBuf::from(trimmed)
    };
    let mut out = PathBuf::new();
    for comp in rel.components() {
        match comp {
            Component::Normal(p) => out.push(p),
            Component::CurDir => {}
            _ => return None,
        }
    }
    Some(out)
}

fn write_simple_response(stream: &mut TcpStream, status: &str, content_type: &str, body: &[u8]) {
    let header = format!(
        "HTTP/1.1 {status}\r\nContent-Type: {content_type}\r\nContent-Length: {}\r\nCache-Control: no-cache\r\nConnection: close\r\n\r\n",
        body.len()
    );
    let _ = stream.write_all(header.as_bytes());
    let _ = stream.write_all(body);
}

fn handle_client(mut stream: TcpStream, web_root: Arc<PathBuf>) {
    let _ = stream.set_read_timeout(Some(Duration::from_secs(15)));
    let mut reader = BufReader::new(match stream.try_clone() {
        Ok(s) => s,
        Err(_) => return,
    });

    let mut request_line = String::new();
    if reader.read_line(&mut request_line).unwrap_or(0) == 0 {
        return;
    }
    let mut parts = request_line.trim_end().split_whitespace();
    let method = parts.next().unwrap_or("").to_string();
    let target = parts.next().unwrap_or("/").to_string();
    if method.is_empty() {
        return;
    }

    loop {
        let mut line = String::new();
        if reader.read_line(&mut line).unwrap_or(0) == 0 {
            break;
        }
        if line.trim_end_matches(['\r', '\n']).is_empty() {
            break;
        }
    }

    if method != "GET" && method != "HEAD" {
        write_simple_response(
            &mut stream,
            "405 Method Not Allowed",
            "text/plain; charset=utf-8",
            b"method not allowed",
        );
        return;
    }

    let rel = match sanitize_rel_path(&target) {
        Some(r) => r,
        None => {
            write_simple_response(
                &mut stream,
                "403 Forbidden",
                "text/plain; charset=utf-8",
                b"forbidden",
            );
            return;
        }
    };

    let candidate = web_root.join(&rel);
    let file_path = if candidate.is_file() {
        candidate
    } else {
        web_root.join("index.html")
    };

    match fs::read(&file_path) {
        Ok(bytes) => {
            let ct = content_type_for(&file_path);
            if method == "HEAD" {
                let header = format!(
                    "HTTP/1.1 200 OK\r\nContent-Type: {ct}\r\nContent-Length: {}\r\nCache-Control: no-cache\r\nConnection: close\r\n\r\n",
                    bytes.len()
                );
                let _ = stream.write_all(header.as_bytes());
            } else {
                write_simple_response(&mut stream, "200 OK", ct, &bytes);
            }
        }
        Err(_) => {
            write_simple_response(
                &mut stream,
                "404 Not Found",
                "text/plain; charset=utf-8",
                b"not found",
            );
        }
    }
}

fn http_probe(port: u16, path: &str) -> Result<(u16, String), String> {
    let mut stream = TcpStream::connect(("127.0.0.1", port))
        .map_err(|e| format!("connect 127.0.0.1:{port} failed: {e}"))?;
    let _ = stream.set_read_timeout(Some(Duration::from_secs(5)));
    let _ = stream.set_write_timeout(Some(Duration::from_secs(5)));
    let req = format!(
        "GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n"
    );
    stream
        .write_all(req.as_bytes())
        .map_err(|e| format!("write probe failed: {e}"))?;
    let mut buf = String::new();
    stream
        .read_to_string(&mut buf)
        .map_err(|e| format!("read probe failed: {e}"))?;
    let status = buf
        .lines()
        .next()
        .and_then(|line| line.split_whitespace().nth(1))
        .and_then(|code| code.parse::<u16>().ok())
        .ok_or_else(|| format!("malformed HTTP response on {path}"))?;
    let body = buf
        .split_once("\r\n\r\n")
        .map(|(_, b)| b.to_string())
        .unwrap_or_default();
    Ok((status, body))
}

fn open_browser(url: &str) {
    #[cfg(target_os = "windows")]
    {
        let _ = Command::new("cmd")
            .args(["/C", "start", "", url])
            .spawn();
    }
    #[cfg(target_os = "macos")]
    {
        let _ = Command::new("open").arg(url).spawn();
    }
    #[cfg(all(unix, not(target_os = "macos")))]
    {
        let _ = Command::new("xdg-open").arg(url).spawn();
    }
}

fn bind_listener(requested_port: Option<u16>) -> Result<TcpListener, String> {
    if let Some(p) = requested_port {
        return TcpListener::bind(("127.0.0.1", p))
            .map_err(|e| format!("failed to bind 127.0.0.1:{p}: {e}"));
    }
    match TcpListener::bind(("127.0.0.1", DEFAULT_PORT)) {
        Ok(l) => Ok(l),
        Err(_) => TcpListener::bind("127.0.0.1:0")
            .map_err(|e| format!("failed to bind fallback loopback port: {e}")),
    }
}

fn run_self_check(bundle_dir: &Path) -> Result<(), String> {
    let web_root = Arc::new(bundle_dir.join("web"));
    let listener = TcpListener::bind("127.0.0.1:0")
        .map_err(|e| format!("failed to bind ephemeral loopback port: {e}"))?;
    let port = listener
        .local_addr()
        .map_err(|e| format!("cannot inspect bound port: {e}"))?
        .port();
    let _ = listener.set_nonblocking(true);

    let stop = Arc::new(AtomicBool::new(false));
    let stop_srv = Arc::clone(&stop);
    let root_srv = Arc::clone(&web_root);
    let server = thread::spawn(move || {
        while !stop_srv.load(Ordering::Relaxed) {
            match listener.accept() {
                Ok((stream, _)) => {
                    let _ = stream.set_nonblocking(false);
                    handle_client(stream, Arc::clone(&root_srv));
                }
                Err(ref e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                    thread::sleep(Duration::from_millis(10));
                }
                Err(_) => break,
            }
        }
    });

    thread::sleep(Duration::from_millis(20));
    let probe_res = http_probe(port, "/");
    stop.store(true, Ordering::Relaxed);
    let _ = server.join();

    let (status, body) = probe_res?;
    if status != 200 {
        return Err(format!("GET / returned HTTP {status} (expected 200)"));
    }
    if !body.contains("<div id=\"app\"") {
        return Err("GET / response missing '<div id=\"app\"'".to_string());
    }
    println!(
        "AUTOCALC_SELF_CHECK_OK version={VERSION} bundle={} front={port}",
        bundle_dir.display()
    );
    Ok(())
}

fn print_help() {
    println!(
        "auto-calc {VERSION}\n\
         Zero-dependency portable launcher for AutoCalc.\n\n\
         Usage:\n\
           auto-calc [OPTIONS]\n\n\
         Options:\n\
           --version       Print version and exit\n\
           --help          Print this help and exit\n\
           --self-check    Start loopback server, verify GET /, and exit\n\
           --port <N>      Bind specific loopback port (default: {DEFAULT_PORT})\n\
           --no-open       Do not open the system browser automatically"
    );
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let mut self_check = false;
    let mut no_open = false;
    let mut requested_port: Option<u16> = None;

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--version" | "-V" => {
                println!("auto-calc {VERSION}");
                return;
            }
            "--help" | "-h" => {
                print_help();
                return;
            }
            "--self-check" => {
                self_check = true;
            }
            "--no-open" => {
                no_open = true;
            }
            "--port" => {
                i += 1;
                if i >= args.len() {
                    eprintln!("auto-calc: --port requires a numeric argument");
                    std::process::exit(2);
                }
                match args[i].parse::<u16>() {
                    Ok(p) if p > 0 => requested_port = Some(p),
                    _ => {
                        eprintln!("auto-calc: invalid --port value: {}", args[i]);
                        std::process::exit(2);
                    }
                }
            }
            other => {
                eprintln!("auto-calc: unknown option: {other}");
                std::process::exit(2);
            }
        }
        i += 1;
    }

    let bundle_dir = match resolve_bundle_dir() {
        Ok(d) => d,
        Err(e) => {
            if self_check {
                eprintln!("AUTOCALC_SELF_CHECK_FAILED: {e}");
            } else {
                eprintln!("auto-calc: {e}");
            }
            std::process::exit(1);
        }
    };

    if self_check {
        if let Err(e) = run_self_check(&bundle_dir) {
            eprintln!("AUTOCALC_SELF_CHECK_FAILED: {e}");
            std::process::exit(1);
        }
        return;
    }

    let listener = match bind_listener(requested_port) {
        Ok(l) => l,
        Err(e) => {
            eprintln!("auto-calc: {e}");
            std::process::exit(1);
        }
    };
    let port = match listener.local_addr() {
        Ok(addr) => addr.port(),
        Err(e) => {
            eprintln!("auto-calc: cannot inspect bound address: {e}");
            std::process::exit(1);
        }
    };
    let url = format!("http://127.0.0.1:{port}");
    println!("AutoCalc {VERSION} listening on {url}");
    if !no_open {
        open_browser(&url);
    }

    let web_root = Arc::new(bundle_dir.join("web"));
    for incoming in listener.incoming() {
        if let Ok(stream) = incoming {
            let root = Arc::clone(&web_root);
            thread::spawn(move || handle_client(stream, root));
        }
    }
}

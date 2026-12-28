fn main() {
    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("windows") {
        println!("cargo:rustc-link-arg=/STACK:67108864");
        println!("cargo:rerun-if-changed=calculator.ico");
        println!("cargo:rerun-if-changed=calculator.rc");
        embed_resource::compile("calculator.rc", embed_resource::NONE)
            .manifest_required()
            .expect("compile AutoCalc icon");
    }
}

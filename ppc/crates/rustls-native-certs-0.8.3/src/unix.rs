// Modified by Codex PPC contributors for PowerPC Leopard (rustls-native-certs-0.8.3.patch).
use crate::{CertPaths, CertificateResult};

pub fn load_native_certs() -> CertificateResult {
    let likely_locations = openssl_probe::probe();
    CertPaths {
        file: likely_locations.cert_file.or_else(|| Some("/opt/local/etc/openssl/cert.pem".into())),
        dirs: likely_locations.cert_dir,
    }
    .load()
}

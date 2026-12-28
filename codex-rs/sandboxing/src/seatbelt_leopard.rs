// Modified by Codex PPC contributors for PowerPC Leopard (codex.patch).
// Leopard predates modern Seatbelt filters. Restrict the supported policy
// rather than discarding exclusions or accepting unrepresentable grants.
use super::*;

pub(super) fn prepare(
    args: CreateSeatbeltCommandArgsParams<'_>,
    profile: MacosSeatbeltProfile,
) -> Result<Vec<String>, SeatbeltPreparationError> {
    let fs = args.file_system_sandbox_policy;
    if fs.kind != codex_protocol::permissions::FileSystemSandboxKind::Restricted
        || !fs.has_full_disk_read_access()
        || fs.entries.iter().any(|e| !e.access.can_read())
        || profile == MacosSeatbeltProfile::ProcessWithInheritedTerminal
        || args.enforce_managed_network
        || args.managed_network.is_some()
        || args.network_sandbox_policy.is_enabled()
        || !args.extra_allow_unix_sockets.is_empty()
    {
        return Err(SeatbeltPreparationError::FileSystem(
            "Leopard supports only isolated commands without network access".into(),
        ));
    }
    let root = args
        .sandbox_policy_cwd
        .canonicalize()
        .map_err(|err| SeatbeltPreparationError::FileSystem(err.to_string()))?;
    let workspace = root
        .to_str()
        .filter(|s| {
            root.is_dir()
                && root.components().count() >= 4
                && s.bytes()
                    .all(|c| c.is_ascii_alphanumeric() || b"/_- .".contains(&c))
        })
        .ok_or_else(|| {
            SeatbeltPreparationError::FileSystem(
                "Leopard requires a nested workspace with a simple ASCII path".into(),
            )
        })?;
    let mut policy = include_str!("seatbelt_leopard.sbpl").to_owned();
    if fs.entries.iter().any(|e| e.access.can_write()) {
        // Resolve Codex's actual grant. Never turn a tmpdir or an additional
        // writable root into permission to write the current directory.
        let (resolved, entries) = fs
            .resolve_for_seatbelt(args.sandbox_policy_cwd, &[])
            .map_err(|err| SeatbeltPreparationError::FileSystem(err.to_string()))?;
        let grant = resolved
            .writable_roots
            .iter()
            .find(|r| r.root.as_path() == root);
        let Some(grant) = grant else {
            return Err(SeatbeltPreparationError::FileSystem(
                "Leopard requires an explicit writable workspace root".into(),
            ));
        };
        // The profile denies every hidden component. Do not silently
        // discard additional read-only boundaries it cannot represent.
        if !root.starts_with("/Users")
            || workspace.contains("/.")
            || !entries.allows_grant(&grant.root, &grant.root)
            || !resolved.unreadable_roots.is_empty()
            || !resolved.unreadable_globs.is_empty()
            || grant.read_only_subpaths.iter().any(|p| {
                p.as_path().strip_prefix(&root).is_ok_and(|rel| {
                    !rel.components()
                        .any(|c| c.as_os_str().as_encoded_bytes().starts_with(b"."))
                })
            })
            || grant
                .protected_metadata_names
                .iter()
                .any(|name| !name.starts_with('.'))
        {
            return Err(SeatbeltPreparationError::FileSystem(
                "Leopard cannot represent these workspace boundaries".into(),
            ));
        }
        policy.push_str(include_str!("seatbelt_leopard_write.sbpl"));
    }
    let policy = policy.replace("WORKSPACE", &workspace.replace('.', "[.]"));
    // A relocated filesystem helper must be able to load its own private
    // libraries. Restrict this to the standalone layout and literal filenames.
    let mut policy = policy;
    if let Ok(exe) = std::env::current_exe().and_then(std::fs::canonicalize)
        && exe.ends_with("libexec/codex-ppc/runtime/codex")
        && let Some(dir) = exe.parent().and_then(Path::to_str)
        && dir.bytes().all(|c| c.is_ascii_alphanumeric() || b"/_- .".contains(&c))
    {
        let dir = dir.replace('.', "[.]");
        policy.push_str(&format!(
            r##"(allow file-read* (regex #"^{dir}/(codex|(ssl|crypto|iconv|z|gcc|gccs|gcceh)[.]dylib)$"))"##,
        ));
    }
    let mut command = vec!["-p".to_owned(), policy, "--".to_owned()];
    command.extend(args.command);
    Ok(command)
}

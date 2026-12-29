// Codex PPC: use the Launch Services API present in the 10.5 SDK.
use crate::{Browser, BrowserOptions, Error, ErrorKind, Result, TargetType};
use std::ffi::c_void;
use std::ptr;

type CFURLRef = *const c_void;

#[link(name = "CoreFoundation", kind = "framework")]
extern "C" {
    fn CFURLCreateWithBytes(
        allocator: *const c_void,
        bytes: *const u8,
        length: isize,
        encoding: u32,
        base: CFURLRef,
    ) -> CFURLRef;
    fn CFRelease(value: CFURLRef);
}

#[link(name = "CoreServices", kind = "framework")]
extern "C" {
    fn LSGetApplicationForURL(
        url: CFURLRef,
        roles: u32,
        app_ref: *mut c_void,
        app_url: *mut CFURLRef,
    ) -> i32;
    fn LSOpenCFURLRef(url: CFURLRef, launched: *mut CFURLRef) -> i32;
}

pub(super) fn open_browser_internal(
    browser: Browser,
    target: &TargetType,
    options: &BrowserOptions,
) -> Result<()> {
    if !matches!(browser, Browser::Default) || !matches!(target.0.scheme(), "http" | "https") {
        return Err(Error::new(
            ErrorKind::Unsupported,
            "expected a default browser and web URL",
        ));
    }
    const UTF8: u32 = 0x0800_0100;
    // SAFETY: Core Foundation copies the borrowed URL bytes. Both Launch
    // Services calls borrow the created URL and permit null output pointers.
    let status = unsafe {
        let url = CFURLCreateWithBytes(
            ptr::null(),
            target.as_ptr(),
            target.len() as isize,
            UTF8,
            ptr::null(),
        );
        if url.is_null() {
            return Err(Error::new(ErrorKind::InvalidInput, "invalid web URL"));
        }
        let status = if options.dry_run {
            LSGetApplicationForURL(url, u32::MAX, ptr::null_mut(), ptr::null_mut())
        } else {
            LSOpenCFURLRef(url, ptr::null_mut())
        };
        CFRelease(url);
        status
    };
    match status {
        0 => Ok(()),
        -10814 => Err(Error::new(ErrorKind::NotFound, "no default browser")),
        _ => Err(Error::other(format!("Launch Services returned {status}"))),
    }
}

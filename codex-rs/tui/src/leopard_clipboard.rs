// Modified by Codex PPC contributors for PowerPC Leopard (codex.patch).
// Leopard's NSPasteboard predates the pasteboard item and object APIs.
#![allow(deprecated)]
use objc2::rc::autoreleasepool;
use objc2::runtime::AnyObject;
use objc2_app_kit::{NSFilenamesPboardType, NSHTMLPboardType, NSPasteboard, NSStringPboardType, NSTIFFPboardType};
use objc2_foundation::{NSArray, NSString};
use std::path::PathBuf;

pub(crate) fn write(text: &str, html: Option<&str>) -> Result<(), String> {
    autoreleasepool(|_| {
        let board = NSPasteboard::generalPasteboard();
        let plain = unsafe { NSStringPboardType };
        let rich = unsafe { NSHTMLPboardType };
        let types = if html.is_some() { NSArray::from_slice(&[plain, rich]) } else { NSArray::from_slice(&[plain]) };
        // All data is supplied immediately, so there is no lazy owner.
        unsafe { board.declareTypes_owner(&types, None); }
        if !board.setString_forType(&NSString::from_str(text), plain) {
            return Err("Could not write clipboard text".into());
        }
        if let Some(markup) = html {
            let _ = board.setString_forType(&NSString::from_str(markup), rich);
        }
        Ok(())
    })
}

pub(crate) fn text() -> Result<String, arboard::Error> {
    autoreleasepool(|_| NSPasteboard::generalPasteboard()
        .stringForType(unsafe { NSStringPboardType })
        .map(|s| s.to_string()).ok_or(arboard::Error::ContentNotAvailable))
}

pub(crate) fn files() -> Vec<PathBuf> {
    autoreleasepool(|_| {
        let Some(value) = NSPasteboard::generalPasteboard().propertyListForType(unsafe { NSFilenamesPboardType }) else {
            return Vec::new();
        };
        let Ok(paths) = value.downcast::<NSArray<AnyObject>>() else { return Vec::new() };
        paths.iter().filter_map(|p| p.downcast::<NSString>().ok())
            .map(|s| PathBuf::from(s.to_string())).collect()
    })
}

pub(crate) fn image() -> Option<image::DynamicImage> {
    autoreleasepool(|_| {
        let bytes = NSPasteboard::generalPasteboard().dataForType(unsafe { NSTIFFPboardType })?.to_vec();
        let reader = image::ImageReader::with_format(std::io::Cursor::new(bytes), image::ImageFormat::Tiff);
        crate::image_decode::decode_oriented(reader, image::Limits::default()).ok()
    })
}

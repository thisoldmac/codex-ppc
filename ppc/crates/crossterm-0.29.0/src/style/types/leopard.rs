// Modified by Codex PPC contributors for PowerPC Leopard (crossterm-0.29.0.patch).
// Terminal 133 and 2.0 read the 5 in an indexed SGR as blink.
// Use the terminal's own foreground and background for neutral shades.
use super::{Colored, Color};
use std::sync::OnceLock;

pub(super) fn enabled() -> bool {
    static ENABLED: OnceLock<bool> = OnceLock::new();
    *ENABLED.get_or_init(|| {
        std::env::var("TERM_PROGRAM").as_deref() == Ok("Apple_Terminal")
            || std::env::var("TERM").as_deref() == Ok("xterm-color")
    })
}

fn rgb(r: u8, g: u8, b: u8) -> u8 {
    let lo = r.min(g).min(b);
    let hi = r.max(g).max(b);
    if hi - lo < 25 { return 9; }
    // Hue sectors for the six chromatic ANSI colors.
    let threshold = lo + (hi - lo) / 2;
    (r > threshold) as u8 | (((g > threshold) as u8) << 1) | (((b > threshold) as u8) << 2)
}

fn index(n: u8) -> u8 {
    match n {
        0..=15 => n % 8,
        16..=231 => {
            let levels = [0, 95, 135, 175, 215, 255];
            let i = usize::from(n - 16);
            rgb(levels[i / 36], levels[(i / 6) % 6], levels[i % 6])
        }
        _ => 9,
    }
}

pub(super) fn sgr(value: Colored) -> u8 {
    use Color::*;
    let (base, color) = match value {
        Colored::ForegroundColor(c) => (30, c),
        Colored::BackgroundColor(c) => (40, c),
        Colored::UnderlineColor(_) => return 59,
    };
    let n = match color {
        Reset => 9,
        Black | DarkGrey => 0,
        DarkRed | Red => 1,
        DarkGreen | Green => 2,
        DarkYellow | Yellow => 3,
        DarkBlue | Blue => 4,
        DarkMagenta | Magenta => 5,
        DarkCyan | Cyan => 6,
        Grey | White => 7,
        AnsiValue(i) => index(i),
        Rgb { r, g, b } => rgb(r,g,b),
    };
    base + n
}

// Quantize both channels together. On a highlighted diff row the original
// pastel fill and the syntax token can otherwise become exactly the same ink.
pub(super) fn pair(fg: Color, bg: Color) -> (u8, u8) {
    let paper = sgr(Colored::BackgroundColor(bg));
    let ink = match paper {
        40 | 44 => 37,
        41..=47 => 30,
        _ => match sgr(Colored::ForegroundColor(fg)) {
            30 | 37 => 39,
            n => n,
        },
    };
    (ink, paper)
}

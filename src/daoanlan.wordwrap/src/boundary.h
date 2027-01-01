#pragma once
// Return a character count, not a byte offset. Consume the separator on
// the preceding line. For unbroken tokens keep the engine's progress rule.
// Supports ASCII Latin plus European/Italian accented Latin letters and punctuation.
template<class T>
constexpr unsigned boundary(const T* s, unsigned n, unsigned fit) {
    if (!fit || fit >= n) return fit;
    auto latin = [](unsigned c) {
        return (c >= 33 && c <= 126) ||
               (c >= 0x00C0 && c <= 0x024F) || // Latin-1 Supplement & Extended-A/B
               c == 0x00A1 || c == 0x00AB || c == 0x00BB || c == 0x00BF ||
               c == 0x2013 || c == 0x2014 || c == 0x2018 || c == 0x2019 ||
               c == 0x201C || c == 0x201D || c == 0x2026 || c == 0x20AC;
    };
    // A separator just beyond the visible edge has no ink. Keep it on
    // this line rather than indenting the next one; never eat the last glyph.
    if (fit + 1 < n && s[fit] == ' ' && latin(s[fit - 1]) && latin(s[fit + 1])) return fit + 1;
    if (!latin(s[fit - 1]) || !latin(s[fit])) return fit;
    for (auto i = fit; i > 0; --i) {
        if (s[i - 1] == ' ' || s[i - 1] == '\t') {
            auto j = i - 1;
            while (j && (s[j - 1] == ' ' || s[j - 1] == '\t')) --j;
            return j && latin(s[j - 1]) ? i : fit;
        }
        if (!latin(s[i - 1])) break;
    }
    return fit;
}

static_assert(boundary("one two", 7, 5) == 4);
static_assert(boundary("one two", 7, 3) == 4);
static_assert(boundary("one  two", 8, 6) == 5);
static_assert(boundary("one two", 7, 4) == 4);
static_assert(boundary("one two", 7, 7) == 7);
static_assert(boundary("one two", 7, 0) == 0);
static_assert(boundary("go don't", 8, 6) == 3);
static_assert(boundary("extraordinary", 13, 6) == 6);
static_assert(boundary(U"abc \u4e00\u4e8c", 6, 5) == 5);
// Italian accented words:
static_assert(boundary(U"perch\u00e9 citt\u00e0", 12, 9) == 7);
static_assert(boundary(U"cos\u00ec pi\u00f9", 8, 6) == 5);
static_assert(boundary(U"citt\u00e0 bella", 11, 5) == 6);

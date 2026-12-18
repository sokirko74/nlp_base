// ==========  This file is under  LGPL, the GNU Lesser General Public License
// ==========  Dialing Graphematical Module (www.aot.ru)

#include "GraChars.h"

#include <cwctype>
#include <vector>

static bool uses_cp1251(MorphLanguageEnum langua)
{
    return langua == morphRussian || langua == morphFioDisclosures;
}

// The characters of the code pages (cp1251 for Russian, cp1252 for German and English) that are not ASCII and
// their classes. The classes come from the alphabet tables of the single-byte morphology, with their quirks: the
// Cyrillic letters of cp1251 at the places of the Latin letters of cp1252 have English and German classes, the Latin
// letters of cp1252 at the places of the Russian letters have Russian classes.
// The other Cyrillic letters of cp1251 (Ukrainian, Belarusian, Serbian, Macedonian: І Ї Є Ґ Ў Ј Ђ Љ...) have the
// Russian classes too.
struct TCharClasses
{
    char32_t m_Char;
    uint16_t m_Classes;
};

static const TCharClasses Cp1251Chars[] = {
    {0x0402, gcRusUpper},                              // 0x80 Ђ
    {0x0403, gcRusUpper},                              // 0x81 Ѓ
    {0x201A, gcPseudoGraph},                           // 0x82 ‚
    {0x0453, gcRusLower},                              // 0x83 ѓ
    {0x201E, gcPseudoGraph},                           // 0x84 „
    {0x2026, gcSinglePunct},                           // 0x85 …
    {0x2020, gcPseudoGraph},                           // 0x86 †
    {0x2021, gcPseudoGraph},                           // 0x87 ‡
    {0x20AC, gcPseudoGraph},                           // 0x88 €
    {0x2030, gcPseudoGraph},                           // 0x89 ‰
    {0x0409, gcRusUpper},                              // 0x8A Љ
    {0x2039, gcPseudoGraph},                           // 0x8B ‹
    {0x040A, gcRusUpper},                              // 0x8C Њ
    {0x040C, gcRusUpper},                              // 0x8D Ќ
    {0x040B, gcRusUpper},                              // 0x8E Ћ
    {0x040F, gcRusUpper},                              // 0x8F Џ
    {0x0452, gcRusLower},                              // 0x90 ђ
    {0x2018, gcPseudoGraph},                           // 0x91 ‘
    {0x2019, gcPseudoGraph},                           // 0x92 ’
    {0x201C, gcPseudoGraph},                           // 0x93 “
    {0x201D, gcPseudoGraph},                           // 0x94 ”
    {0x2022, gcPseudoGraph},                           // 0x95 •
    {0x2013, gcPseudoGraph},                           // 0x96 –
    {0x2014, gcPseudoGraph},                           // 0x97 —
    {0x2122, gcPseudoGraph},                           // 0x99 ™
    {0x0459, gcRusLower},                              // 0x9A љ
    {0x203A, gcPseudoGraph},                           // 0x9B ›
    {0x045A, gcRusLower},                              // 0x9C њ
    {0x045C, gcRusLower},                              // 0x9D ќ
    {0x045B, gcRusLower},                              // 0x9E ћ
    {0x045F, gcRusLower},                              // 0x9F џ
    {0x040E, gcRusUpper},                              // 0xA1 Ў
    {0x045E, gcRusLower},                              // 0xA2 ў
    {0x0408, gcRusUpper},                              // 0xA3 Ј
    {0x00A4, gcPseudoGraph},                           // 0xA4 ¤
    {0x0490, gcRusUpper},                              // 0xA5 Ґ
    {0x00A6, gcPseudoGraph},                           // 0xA6 ¦
    {0x00A7, gcPseudoGraph},                           // 0xA7 §
    {0x0401, gcRusUpper},                              // 0xA8 Ё
    {0x00A9, gcPseudoGraph},                           // 0xA9 ©
    {0x0404, gcRusUpper},                              // 0xAA Є
    {0x00AB, gcPseudoGraph},                           // 0xAB «
    {0x00AC, gcPseudoGraph},                           // 0xAC ¬
    {0x00AD, gcPseudoGraph},                           // 0xAD
    {0x00AE, gcPseudoGraph},                           // 0xAE ®
    {0x0407, gcRusUpper},                              // 0xAF Ї
    {0x00B0, gcPseudoGraph | gcSinglePunct},           // 0xB0 °
    {0x00B1, gcPseudoGraph},                           // 0xB1 ±
    {0x0406, gcRusUpper},                              // 0xB2 І
    {0x0456, gcRusLower},                              // 0xB3 і
    {0x0491, gcRusLower},                              // 0xB4 ґ
    {0x00B5, gcGerUpper | gcGerLower | gcPseudoGraph}, // 0xB5 µ
    {0x00B6, gcSinglePunct},                           // 0xB6 ¶
    {0x00B7, gcSinglePunct},                           // 0xB7 ·
    {0x0451, gcRusLower},                              // 0xB8 ё
    {0x2116, gcSinglePunct},                           // 0xB9 №
    {0x0454, gcRusLower},                              // 0xBA є
    {0x00BB, gcPseudoGraph},                           // 0xBB »
    {0x0458, gcRusLower},                              // 0xBC ј
    {0x0405, gcRusUpper},                              // 0xBD Ѕ
    {0x0455, gcRusLower},                              // 0xBE ѕ
    {0x0457, gcRusLower},                              // 0xBF ї
    {0x0410, gcRusUpper},                              // 0xC0 А
    {0x0411, gcRusUpper},                              // 0xC1 Б
    {0x0412, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xC2 В
    {0x0413, gcRusUpper},                              // 0xC3 Г
    {0x0414, gcRusUpper | gcGerUpper},                 // 0xC4 Д
    {0x0415, gcRusUpper},                              // 0xC5 Е
    {0x0416, gcRusUpper},                              // 0xC6 Ж
    {0x0417, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xC7 З
    {0x0418, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xC8 И
    {0x0419, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xC9 Й
    {0x041A, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xCA К
    {0x041B, gcRusUpper},                              // 0xCB Л
    {0x041C, gcRusUpper},                              // 0xCC М
    {0x041D, gcRusUpper},                              // 0xCD Н
    {0x041E, gcRusUpper},                              // 0xCE О
    {0x041F, gcRusUpper},                              // 0xCF П
    {0x0420, gcRusUpper},                              // 0xD0 Р
    {0x0421, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xD1 С
    {0x0422, gcRusUpper},                              // 0xD2 Т
    {0x0423, gcRusUpper},                              // 0xD3 У
    {0x0424, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xD4 Ф
    {0x0425, gcRusUpper},                              // 0xD5 Х
    {0x0426, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xD6 Ц
    {0x0427, gcRusUpper},                              // 0xD7 Ч
    {0x0428, gcRusUpper | gcUpRoman},                  // 0xD8 Ш
    {0x0429, gcRusUpper},                              // 0xD9 Щ
    {0x042A, gcRusUpper},                              // 0xDA Ъ
    {0x042B, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xDB Ы
    {0x042C, gcRusUpper | gcGerUpper},                 // 0xDC Ь
    {0x042D, gcRusUpper},                              // 0xDD Э
    {0x042E, gcRusUpper},                              // 0xDE Ю
    {0x042F, gcRusUpper | gcGerUpper | gcGerLower},    // 0xDF Я
    {0x0430, gcRusLower},                              // 0xE0 а
    {0x0431, gcRusLower},                              // 0xE1 б
    {0x0432, gcRusLower | gcGerLower | gcEngLower},    // 0xE2 в
    {0x0433, gcRusLower},                              // 0xE3 г
    {0x0434, gcRusLower | gcGerLower},                 // 0xE4 д
    {0x0435, gcRusLower},                              // 0xE5 е
    {0x0436, gcRusLower},                              // 0xE6 ж
    {0x0437, gcRusLower | gcGerLower | gcEngLower},    // 0xE7 з
    {0x0438, gcRusLower | gcGerLower | gcEngLower},    // 0xE8 и
    {0x0439, gcRusLower | gcGerLower | gcEngLower},    // 0xE9 й
    {0x043A, gcRusLower | gcGerLower | gcEngLower},    // 0xEA к
    {0x043B, gcRusLower},                              // 0xEB л
    {0x043C, gcRusLower},                              // 0xEC м
    {0x043D, gcRusLower},                              // 0xED н
    {0x043E, gcRusLower},                              // 0xEE о
    {0x043F, gcRusLower},                              // 0xEF п
    {0x0440, gcRusLower},                              // 0xF0 р
    {0x0441, gcRusLower | gcGerLower | gcEngLower},    // 0xF1 с
    {0x0442, gcRusLower},                              // 0xF2 т
    {0x0443, gcRusLower},                              // 0xF3 у
    {0x0444, gcRusLower | gcGerLower | gcEngLower},    // 0xF4 ф
    {0x0445, gcRusLower},                              // 0xF5 х
    {0x0446, gcRusLower | gcGerLower | gcEngLower},    // 0xF6 ц
    {0x0447, gcRusLower},                              // 0xF7 ч
    {0x0448, gcRusLower},                              // 0xF8 ш
    {0x0449, gcRusLower},                              // 0xF9 щ
    {0x044A, gcRusLower},                              // 0xFA ъ
    {0x044B, gcRusLower | gcGerLower | gcEngLower},    // 0xFB ы
    {0x044C, gcRusLower | gcGerLower},                 // 0xFC ь
    {0x044D, gcRusLower},                              // 0xFD э
    {0x044E, gcRusLower},                              // 0xFE ю
    {0x044F, gcRusLower},                              // 0xFF я
};

static const TCharClasses Cp1252Chars[] = {
    {0x20AC, gcPseudoGraph},                           // 0x80 €
    {0x201A, gcPseudoGraph},                           // 0x82 ‚
    {0x0192, gcPseudoGraph},                           // 0x83 ƒ
    {0x201E, gcPseudoGraph},                           // 0x84 „
    {0x2026, gcSinglePunct},                           // 0x85 …
    {0x2020, gcPseudoGraph},                           // 0x86 †
    {0x2021, gcPseudoGraph},                           // 0x87 ‡
    {0x02C6, gcPseudoGraph},                           // 0x88 ˆ
    {0x2030, gcPseudoGraph},                           // 0x89 ‰
    {0x0160, 0},                                       // 0x8A Š
    {0x2039, gcPseudoGraph},                           // 0x8B ‹
    {0x0152, gcPseudoGraph},                           // 0x8C Œ
    {0x017D, gcPseudoGraph},                           // 0x8E Ž
    {0x2018, gcPseudoGraph},                           // 0x91 ‘
    {0x2019, gcPseudoGraph},                           // 0x92 ’
    {0x201C, gcPseudoGraph},                           // 0x93 “
    {0x201D, gcPseudoGraph},                           // 0x94 ”
    {0x2022, gcPseudoGraph},                           // 0x95 •
    {0x2013, gcPseudoGraph},                           // 0x96 –
    {0x2014, gcPseudoGraph},                           // 0x97 —
    {0x02DC, gcPseudoGraph},                           // 0x98 ˜
    {0x2122, gcPseudoGraph},                           // 0x99 ™
    {0x0161, gcPseudoGraph},                           // 0x9A š
    {0x203A, gcPseudoGraph},                           // 0x9B ›
    {0x0153, gcPseudoGraph},                           // 0x9C œ
    {0x017E, gcPseudoGraph},                           // 0x9E ž
    {0x0178, gcPseudoGraph},                           // 0x9F Ÿ
    {0x00A1, gcPseudoGraph},                           // 0xA1 ¡
    {0x00A2, gcPseudoGraph},                           // 0xA2 ¢
    {0x00A3, gcPseudoGraph},                           // 0xA3 £
    {0x00A4, gcPseudoGraph},                           // 0xA4 ¤
    {0x00A5, gcPseudoGraph},                           // 0xA5 ¥
    {0x00A6, gcPseudoGraph},                           // 0xA6 ¦
    {0x00A7, gcPseudoGraph},                           // 0xA7 §
    {0x00A8, gcRusUpper | gcPseudoGraph},              // 0xA8 ¨
    {0x00A9, gcPseudoGraph},                           // 0xA9 ©
    {0x00AA, gcPseudoGraph},                           // 0xAA ª
    {0x00AB, gcPseudoGraph},                           // 0xAB «
    {0x00AC, gcPseudoGraph},                           // 0xAC ¬
    {0x00AD, gcPseudoGraph},                           // 0xAD
    {0x00AE, gcPseudoGraph},                           // 0xAE ®
    {0x00AF, gcPseudoGraph},                           // 0xAF ¯
    {0x00B0, gcPseudoGraph | gcSinglePunct},           // 0xB0 °
    {0x00B1, gcPseudoGraph},                           // 0xB1 ±
    {0x00B2, gcPseudoGraph},                           // 0xB2 ²
    {0x00B3, gcPseudoGraph},                           // 0xB3 ³
    {0x00B4, gcPseudoGraph},                           // 0xB4 ´
    {0x00B5, gcGerUpper | gcGerLower | gcPseudoGraph}, // 0xB5 µ
    {0x00B6, gcSinglePunct},                           // 0xB6 ¶
    {0x00B7, gcSinglePunct},                           // 0xB7 ·
    {0x00B8, gcRusLower},                              // 0xB8 ¸
    {0x00B9, gcSinglePunct},                           // 0xB9 ¹
    {0x00BA, gcPseudoGraph},                           // 0xBA º
    {0x00BB, gcPseudoGraph},                           // 0xBB »
    {0x00BC, gcPseudoGraph},                           // 0xBC ¼
    {0x00BD, gcPseudoGraph},                           // 0xBD ½
    {0x00BE, gcPseudoGraph},                           // 0xBE ¾
    {0x00BF, gcPseudoGraph},                           // 0xBF ¿
    {0x00C0, gcRusUpper},                              // 0xC0 À
    {0x00C1, gcRusUpper},                              // 0xC1 Á
    {0x00C2, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xC2 Â
    {0x00C3, gcRusUpper},                              // 0xC3 Ã
    {0x00C4, gcRusUpper | gcGerUpper},                 // 0xC4 Ä
    {0x00C5, gcRusUpper},                              // 0xC5 Å
    {0x00C6, gcRusUpper},                              // 0xC6 Æ
    {0x00C7, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xC7 Ç
    {0x00C8, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xC8 È
    {0x00C9, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xC9 É
    {0x00CA, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xCA Ê
    {0x00CB, gcRusUpper},                              // 0xCB Ë
    {0x00CC, gcRusUpper},                              // 0xCC Ì
    {0x00CD, gcRusUpper},                              // 0xCD Í
    {0x00CE, gcRusUpper},                              // 0xCE Î
    {0x00CF, gcRusUpper},                              // 0xCF Ï
    {0x00D0, gcRusUpper},                              // 0xD0 Ð
    {0x00D1, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xD1 Ñ
    {0x00D2, gcRusUpper},                              // 0xD2 Ò
    {0x00D3, gcRusUpper},                              // 0xD3 Ó
    {0x00D4, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xD4 Ô
    {0x00D5, gcRusUpper},                              // 0xD5 Õ
    {0x00D6, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xD6 Ö
    {0x00D7, gcRusUpper},                              // 0xD7 ×
    {0x00D8, gcRusUpper | gcUpRoman},                  // 0xD8 Ø
    {0x00D9, gcRusUpper},                              // 0xD9 Ù
    {0x00DA, gcRusUpper},                              // 0xDA Ú
    {0x00DB, gcRusUpper | gcGerUpper | gcEngUpper},    // 0xDB Û
    {0x00DC, gcRusUpper | gcGerUpper},                 // 0xDC Ü
    {0x00DD, gcRusUpper},                              // 0xDD Ý
    {0x00DE, gcRusUpper},                              // 0xDE Þ
    {0x00DF, gcRusUpper | gcGerUpper | gcGerLower},    // 0xDF ß
    {0x00E0, gcRusLower},                              // 0xE0 à
    {0x00E1, gcRusLower},                              // 0xE1 á
    {0x00E2, gcRusLower | gcGerLower | gcEngLower},    // 0xE2 â
    {0x00E3, gcRusLower},                              // 0xE3 ã
    {0x00E4, gcRusLower | gcGerLower},                 // 0xE4 ä
    {0x00E5, gcRusLower},                              // 0xE5 å
    {0x00E6, gcRusLower},                              // 0xE6 æ
    {0x00E7, gcRusLower | gcGerLower | gcEngLower},    // 0xE7 ç
    {0x00E8, gcRusLower | gcGerLower | gcEngLower},    // 0xE8 è
    {0x00E9, gcRusLower | gcGerLower | gcEngLower},    // 0xE9 é
    {0x00EA, gcRusLower | gcGerLower | gcEngLower},    // 0xEA ê
    {0x00EB, gcRusLower},                              // 0xEB ë
    {0x00EC, gcRusLower},                              // 0xEC ì
    {0x00ED, gcRusLower},                              // 0xED í
    {0x00EE, gcRusLower},                              // 0xEE î
    {0x00EF, gcRusLower},                              // 0xEF ï
    {0x00F0, gcRusLower},                              // 0xF0 ð
    {0x00F1, gcRusLower | gcGerLower | gcEngLower},    // 0xF1 ñ
    {0x00F2, gcRusLower},                              // 0xF2 ò
    {0x00F3, gcRusLower},                              // 0xF3 ó
    {0x00F4, gcRusLower | gcGerLower | gcEngLower},    // 0xF4 ô
    {0x00F5, gcRusLower},                              // 0xF5 õ
    {0x00F6, gcRusLower | gcGerLower | gcEngLower},    // 0xF6 ö
    {0x00F7, gcRusLower},                              // 0xF7 ÷
    {0x00F8, gcRusLower},                              // 0xF8 ø
    {0x00F9, gcRusLower},                              // 0xF9 ù
    {0x00FA, gcRusLower},                              // 0xFA ú
    {0x00FB, gcRusLower | gcGerLower | gcEngLower},    // 0xFB û
    {0x00FC, gcRusLower | gcGerLower},                 // 0xFC ü
    {0x00FD, gcRusLower},                              // 0xFD ý
    {0x00FE, gcRusLower},                              // 0xFE þ
    {0x00FF, gcRusLower},                              // 0xFF ÿ
};

namespace
{
// the classes of the code points of the Basic Multilingual Plane for a code page, 0 if not in the code page
struct TCodePageClasses
{
    std::vector<uint16_t> m_Classes;

    template <size_t N> explicit TCodePageClasses(const TCharClasses (&chars)[N]) : m_Classes(0x10000, 0)
    {
        for (char32_t c = 0; c < 128; ++c)
        {
            uint16_t& r = m_Classes[c];
            r = gcCodePage;
            if (c >= 'A' && c <= 'Z')
                r |= gcGerUpper | gcEngUpper;
            if (c >= 'a' && c <= 'z')
                r |= gcGerLower | gcEngLower;
            if (c == 'I' || c == 'V' || c == 'X' || c == 'L')
                r |= gcUpRoman;
            if (c == 'i' || c == 'v' || c == 'x' || c == 'l')
                r |= gcLwRoman;
            // the apostrophe can be the hard sign in Russian texts: "об'ём"
            if (c == '\'')
                r |= gcRusUpper | gcRusLower;
        }
        for (const auto& c : chars)
        {
            m_Classes[c.m_Char] = c.m_Classes | gcCodePage;
        }
    }
};

const std::vector<uint16_t>& GetCodePageClasses(MorphLanguageEnum langua)
{
    static const TCodePageClasses cp1251(Cp1251Chars);
    static const TCodePageClasses cp1252(Cp1252Chars);
    return uses_cp1251(langua) ? cp1251.m_Classes : cp1252.m_Classes;
}
} // namespace

bool is_unicode_combining_mark(char32_t c)
{
    return (c >= 0x0300 && c <= 0x036F) || (c >= 0x0483 && c <= 0x0489) // Cyrillic
           || (c >= 0x0591 && c <= 0x05C7)                              // Hebrew
           || (c >= 0x064B && c <= 0x065F)                              // Arabic
           || (c >= 0x1AB0 && c <= 0x1AFF) || (c >= 0x1DC0 && c <= 0x1DFF) || (c >= 0x20D0 && c <= 0x20FF) ||
           (c >= 0x2DE0 && c <= 0x2DFF) // Cyrillic
           || (c >= 0xFE20 && c <= 0xFE2F);
}

bool is_unicode_latin_letter(char32_t c)
{
    return ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')) ||
           (c >= 0x00C0 && c <= 0x024F && c != 0x00D7 && c != 0x00F7) || (c >= 0x0250 && c <= 0x02AF) // IPA
           || (c >= 0x1D00 && c <= 0x1D7F) // phonetic extensions
           || (c >= 0x1E00 && c <= 0x1EFF) || (c >= 0x2C60 && c <= 0x2C7F) || (c >= 0xA720 && c <= 0xA7FF) ||
           (c >= 0xAB30 && c <= 0xAB6F) || (c >= 0xFB00 && c <= 0xFB06)     // ligatures
           || (c >= 0xFF21 && c <= 0xFF3A) || (c >= 0xFF41 && c <= 0xFF5A); // fullwidth
}

bool is_unicode_cyrillic_letter(char32_t c)
{
    return (c >= 0x0400 && c <= 0x0481) || (c >= 0x048A && c <= 0x052F) || (c >= 0x1C80 && c <= 0x1C8F) ||
           (c >= 0xA640 && c <= 0xA66E) || (c >= 0xA680 && c <= 0xA69D);
}

bool is_unicode_letter(char32_t c)
{
    return is_unicode_latin_letter(c) || is_unicode_cyrillic_letter(c) || is_unicode_combining_mark(c) ||
           (c >= 0x02B0 && c <= 0x02FF) // modifier letters (the apostrophe U+02BC)
           || (c >= 0x0370 && c <= 0x03FF && c != 0x037E && c != 0x0387 && c != 0x0375 && c != 0x0384 &&
               c != 0x0385)                // Greek
           || (c >= 0x1F00 && c <= 0x1FFF) // Greek extended
           || (c >= 0x0531 && c <= 0x0587) // Armenian
           || (c >= 0x05D0 && c <= 0x05F2) // Hebrew
           || (c >= 0x0620 && c <= 0x064A) || (c >= 0x066E && c <= 0x06D3) || (c >= 0x06FA && c <= 0x06FF) // Arabic
           || (c >= 0x0900 && c <= 0x0D7F && c != 0x0964 && c != 0x0965)                                   // Indic
           || (c >= 0x0E01 && c <= 0x0E3A) || (c >= 0x0E40 && c <= 0x0E4E)                                 // Thai
           || (c >= 0x10A0 && c <= 0x10FF)                                                                 // Georgian
           || (c >= 0x1100 && c <= 0x11FF)                // Hangul Jamo
           || (c >= 0x1200 && c <= 0x135A)                // Ethiopic
           || (c >= 0x3041 && c <= 0x30FF && c != 0x30FB) // Hiragana, Katakana
           || (c >= 0x3400 && c <= 0x4DBF) || (c >= 0x4E00 && c <= 0x9FFF) || (c >= 0xF900 && c <= 0xFAFF) // CJK
           || (c >= 0xAC00 && c <= 0xD7A3)                                                                 // Hangul
           || (c >= 0x20000 && c <= 0x2FFFF);                                                              // CJK
}

static bool is_unicode_space(char32_t c)
{
    return c == 0x00A0 || c == 0x1680 || (c >= 0x2000 && c <= 0x200D) || c == 0x2028 || c == 0x2029 || c == 0x202F ||
           c == 0x205F || c == 0x3000 || c == 0xFEFF;
}

uint16_t gra_classes(char32_t c, MorphLanguageEnum langua)
{
    if (is_raw_utf8_language(langua))
    {
        return (c < 128) ? GetCodePageClasses(morphEnglish)[c] : 0;
    }
    if (c == 0x00A0)
    {
        // the no-break space is a space (it was a pseudo-graphic character of the tables, so "10 000" had a
        // punctuation mark between the numbers and MAPost failed)
        return gcCodePage;
    }
    return (c < 0x10000) ? GetCodePageClasses(langua)[c] : 0;
}

bool gra_is_lower_alpha(char32_t c, MorphLanguageEnum langua)
{
    switch (langua)
    {
    case morphFioDisclosures:
    case morphRussian:
        return gra_is_russian_lower(c, langua);
    case morphEnglish:
        return gra_is_english_lower(c, langua);
    case morphGerman:
        return gra_is_german_lower(c, langua);
    case morphGeneric:
        return c >= 128 || gra_is_english_lower(c, langua);
    default:
        return false;
    }
}

bool gra_is_unknown_letter(char32_t c, MorphLanguageEnum langua)
{
    return !is_raw_utf8_language(langua) && (gra_classes(c, langua) & gcCodePage) == 0 && is_unicode_letter(c);
}

bool gra_is_space(char32_t c, MorphLanguageEnum langua)
{
    if (c == ' ' || c == '\t')
    {
        return true;
    }
    return !is_raw_utf8_language(langua) && is_unicode_space(c) && !is_unicode_letter(c);
}

bool gra_is_unknown_symbol(char32_t c, MorphLanguageEnum langua)
{
    return !is_raw_utf8_language(langua) && (gra_classes(c, langua) & gcCodePage) == 0 && !is_unicode_letter(c) &&
           !is_unicode_space(c);
}

bool is_ascii_punct(char32_t c)
{
    return c < 128 && std::iswpunct(c);
}

static const std::u32string OpenBrackets = U"{[(<";
static const std::u32string CloseBrackets = U"}])>";

int gra_bracket(char32_t c)
{
    if (c == 0)
        return 0;
    if (OpenBrackets.find(c) != std::u32string::npos)
        return 1;
    if (CloseBrackets.find(c) != std::u32string::npos)
        return 2;
    return 0;
}

char32_t gra_dual_bracket(char32_t c)
{
    size_t i = OpenBrackets.find(c);
    if (i != std::u32string::npos)
        return CloseBrackets[i];
    i = CloseBrackets.find(c);
    if (i != std::u32string::npos)
        return OpenBrackets[i];
    return c;
}

// a Latin letter (or a digit) that looks like a Russian letter -> the Russian lowercase letter
static char32_t latin_char_similar_russian_lower_char(char32_t c)
{
    switch (c)
    {
    case 'a':
    case 'A':
        return U'а';
    case 'e':
    case 'E':
        return U'е';
    case 'k':
    case 'K':
        return U'к';
    case 'M':
        return U'м'; // the Latin lowercase m looks different
    case 'H':
        return U'н';
    case 'o':
    case 'O':
    case '0':
        return U'о';
    case 'p':
    case 'P':
        return U'р';
    case 'C':
    case 'c':
        return U'с';
    case 'y':
    case 'Y':
        return U'у';
    case 'X':
    case 'x':
        return U'х';
    default:
        return c;
    }
}

bool gra_super_equal_char(char32_t c1, char32_t c2)
{
    if (c1 == c2 || tolower_utf32(c1) == tolower_utf32(c2))
    {
        return true;
    }
    c1 = latin_char_similar_russian_lower_char(c1);
    c2 = latin_char_similar_russian_lower_char(c2);
    return tolower_utf32(c1) == tolower_utf32(c2);
}

std::u32string utf8_to_u32(const std::string& s)
{
    std::u32string r;
    r.reserve(s.length());
    const unsigned char* p = (const unsigned char*)s.c_str();
    size_t len = s.length();
    size_t i = 0;
    while (i < len)
    {
        unsigned char c = p[i];
        if (c < 0x80)
        {
            r.push_back(c);
            i++;
            continue;
        }
        size_t n = 0;
        char32_t cp = 0;
        char32_t min_cp = 0;
        if (c >= 0xC2 && c <= 0xDF)
        {
            n = 1;
            cp = c & 0x1F;
            min_cp = 0x80;
        }
        else if (c >= 0xE0 && c <= 0xEF)
        {
            n = 2;
            cp = c & 0x0F;
            min_cp = 0x800;
        }
        else if (c >= 0xF0 && c <= 0xF4)
        {
            n = 3;
            cp = c & 0x07;
            min_cp = 0x10000;
        }
        // n continuation bytes, no overlong forms and no surrogates
        bool ok = n > 0;
        for (size_t k = 1; ok && k <= n; ++k)
        {
            if (i + k >= len || (p[i + k] & 0xC0) != 0x80)
            {
                ok = false;
            }
            else
            {
                cp = (cp << 6) | (p[i + k] & 0x3F);
            }
        }
        if (ok && (cp < min_cp || cp > 0x10FFFF || (cp >= 0xD800 && cp <= 0xDFFF)))
        {
            ok = false;
        }
        if (ok)
        {
            r.push_back(cp);
            i += n + 1;
        }
        else
        {
            r.push_back(0xFFFD);
            i++;
        }
    }
    return r;
}

void append_utf8(std::string& s, char32_t c)
{
    if (c < 0x80)
    {
        s.push_back((char)c);
    }
    else if (c < 0x800)
    {
        s.push_back((char)(0xC0 | (c >> 6)));
        s.push_back((char)(0x80 | (c & 0x3F)));
    }
    else if (c < 0x10000)
    {
        s.push_back((char)(0xE0 | (c >> 12)));
        s.push_back((char)(0x80 | ((c >> 6) & 0x3F)));
        s.push_back((char)(0x80 | (c & 0x3F)));
    }
    else
    {
        s.push_back((char)(0xF0 | (c >> 18)));
        s.push_back((char)(0x80 | ((c >> 12) & 0x3F)));
        s.push_back((char)(0x80 | ((c >> 6) & 0x3F)));
        s.push_back((char)(0x80 | (c & 0x3F)));
    }
}

std::string u32_to_utf8(const char32_t* s, size_t len)
{
    std::string r;
    r.reserve(len * 2);
    for (size_t i = 0; i < len; ++i)
    {
        append_utf8(r, s[i]);
    }
    return r;
}

static size_t utf8_sequence_length(unsigned char c)
{
    if (c < 0x80)
        return 1;
    if ((c & 0xE0) == 0xC0)
        return 2;
    if ((c & 0xF0) == 0xE0)
        return 3;
    if ((c & 0xF8) == 0xF0)
        return 4;
    return 1;
}

char32_t utf8_first_char(const std::string& s, size_t& len)
{
    if (s.empty())
    {
        len = 0;
        return 0;
    }
    len = std::min(utf8_sequence_length((unsigned char)s[0]), s.length());
    auto u = utf8_to_u32(s.substr(0, len));
    return u.empty() ? 0 : u[0];
}

char32_t utf8_last_char(const std::string& s)
{
    if (s.empty())
    {
        return 0;
    }
    size_t i = s.length() - 1;
    while (i > 0 && ((unsigned char)s[i] & 0xC0) == 0x80)
    {
        i--;
    }
    auto u = utf8_to_u32(s.substr(i));
    return u.empty() ? 0 : u[0];
}

size_t utf8_char_count(const std::string& s)
{
    size_t count = 0;
    for (unsigned char c : s)
    {
        if ((c & 0xC0) != 0x80)
        {
            count++;
        }
    }
    return count;
}

bool u32_starts_with(const char32_t* s, const char* prefix)
{
    for (; *prefix; ++prefix, ++s)
    {
        if (*s != (char32_t)(unsigned char)*prefix)
        {
            return false;
        }
    }
    return true;
}

std::string gra_make_upper(const std::string& utf8)
{
    std::string r = utf8;
    return MakeUpper(r);
}

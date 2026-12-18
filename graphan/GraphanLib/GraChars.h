// ==========  This file is under  LGPL, the GNU Lesser General Public License
// ==========  Dialing Graphematical Module (www.aot.ru)
#pragma once

#include "nlp_base/common/utilit.h"

#include <string>

// The characters of the graphematics.
// The graphematics reads the utf-8 text as code points (std::u32string, an offset is the number of code points), the
// tokens are utf-8 strings.
// The classes of a character (a letter of the language, the case, a pseudo-graphic character...) depend on the language
// of the text:
//  - ASCII characters: the same for all languages;
//  - the other characters of the code page of the language (cp1251 for Russian, cp1252 for German and English): the
//    tables of GraChars.cpp;
//  - the no-break space and the other Unicode spaces are spaces;
//  - any other letter (Unicode letters and combining marks) is an unknown letter, a part of a word;
//  - any other character (an emoji, a symbol, an invalid utf-8 byte) is an unknown symbol, a one-character punctuation
//    token;
//  - for the raw utf-8 languages (morphGeneric, morphURL) any non-ASCII character is a lowercase letter.

// the paragraph character of old DOS texts (§ in cp437)
const char32_t cParagraph = 21;

// the classes of a character
const uint16_t gcRusUpper = 1;
const uint16_t gcRusLower = 2;
const uint16_t gcGerUpper = 4;
const uint16_t gcGerLower = 8;
const uint16_t gcEngUpper = 16;
const uint16_t gcEngLower = 32;
const uint16_t gcUpRoman = 64;      // an uppercase roman digit
const uint16_t gcLwRoman = 128;     // a lowercase roman digit
const uint16_t gcPseudoGraph = 256; // a repeated pseudo-graphic character is one punctuation token
const uint16_t gcSinglePunct = 512; // a one-character punctuation token: № ¶ · ° …
const uint16_t gcCodePage = 1024;   // a character of the code page of the language (or ASCII)

uint16_t gra_classes(char32_t c, MorphLanguageEnum langua);

inline bool gra_has_class(char32_t c, MorphLanguageEnum langua, uint16_t classes)
{
    return (gra_classes(c, langua) & classes) != 0;
}

inline bool gra_is_russian_upper(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcRusUpper);
}
inline bool gra_is_russian_lower(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcRusLower);
}
inline bool gra_is_russian_alpha(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcRusUpper | gcRusLower);
}
inline bool gra_is_german_upper(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcGerUpper);
}
inline bool gra_is_german_lower(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcGerLower);
}
inline bool gra_is_german_alpha(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcGerUpper | gcGerLower);
}
inline bool gra_is_english_upper(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcEngUpper);
}
inline bool gra_is_english_lower(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcEngLower);
}
inline bool gra_is_english_alpha(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcEngUpper | gcEngLower);
}
inline bool gra_is_upper_roman_digit(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcUpRoman);
}
inline bool gra_is_lower_roman_digit(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcLwRoman);
}
inline bool gra_is_pseudo_graph(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcPseudoGraph);
}
inline bool gra_is_single_punct(char32_t c, MorphLanguageEnum langua)
{
    return gra_has_class(c, langua, gcSinglePunct);
}

// a lowercase (uppercase) letter of the language (for Russian only the Russian letters)
bool gra_is_lower_alpha(char32_t c, MorphLanguageEnum langua);

// a letter that is not in the code page: Unicode letters and combining marks (not for the raw utf-8 languages)
bool gra_is_unknown_letter(char32_t c, MorphLanguageEnum langua);
// a character that is not in the code page and is not a letter or a space (not for the raw utf-8 languages)
bool gra_is_unknown_symbol(char32_t c, MorphLanguageEnum langua);

// a space or a tabulation, the no-break space and the other Unicode spaces
bool gra_is_space(char32_t c, MorphLanguageEnum langua);
// a space or an underscore (the spacing of a spaced word "м а м а")
inline bool gra_is_spc_fill(char32_t c, MorphLanguageEnum langua)
{
    return c == '_' || (c != '\t' && gra_is_space(c, langua));
}

inline bool is_ascii_digit(char32_t c)
{
    return c >= '0' && c <= '9';
}
// the punctuation marks of ASCII
bool is_ascii_punct(char32_t c);

// 1 for an open bracket, 2 for a close bracket ({[(< }])>), 0 otherwise
int gra_bracket(char32_t c);
// the pair of a bracket
char32_t gra_dual_bracket(char32_t c);

// the characters are equal up to the case and up to the Latin letters that look like Russian ones
bool gra_super_equal_char(char32_t c1, char32_t c2);

// a letter that is not in the code page: Unicode letters and combining marks
bool is_unicode_letter(char32_t c);
bool is_unicode_combining_mark(char32_t c);
bool is_unicode_latin_letter(char32_t c);
bool is_unicode_cyrillic_letter(char32_t c);

// utf-8 -> code points; an invalid byte becomes U+FFFD
std::u32string utf8_to_u32(const std::string& s);
std::string u32_to_utf8(const char32_t* s, size_t len);
inline std::string u32_to_utf8(const std::u32string& s)
{
    return u32_to_utf8(s.c_str(), s.length());
}
void append_utf8(std::string& s, char32_t c);

// the first code point of a valid utf-8 string and its length in bytes
char32_t utf8_first_char(const std::string& s, size_t& len);
char32_t utf8_last_char(const std::string& s);
size_t utf8_char_count(const std::string& s);

// s starts with the ASCII string prefix
bool u32_starts_with(const char32_t* s, const char* prefix);

// the upper case of the graphematics (Unicode)
std::string gra_make_upper(const std::string& utf8);

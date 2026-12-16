// ==========  This file is under  LGPL, the GNU Lesser General Public License
// ==========  Dialing Graphematical Module (www.aot.ru)
#pragma once

#include "nlp_base/common/utilit.h"
#include "nlp_base/common/single_byte_encoding.h"

#include <string>

// The characters of the graphematics.
// The graphematics reads the utf-8 text as code points (std::u32string, an offset is the number of code points), the
// tokens are utf-8 strings.
// The classes of a character (a letter of the language, the case, a bracket, a punctuation mark...) are the classes of
// its image, a byte of the alphabet tables of the morphology (single_byte_encoding.h):
//  - a character of the code page of the language (cp1251 for Russian, cp1252 for German and English) -> its byte;
//    except the no-break space U+00A0 -> ' ';
//  - any other letter (Unicode letters and combining marks) -> unknown_char_placeholder(langua), a letter;
//  - any other space -> ' ';
//  - any other character (an emoji, a symbol, an invalid utf-8 byte) -> UnknownSymbolImage, a punctuation mark;
//  - for the raw utf-8 languages (morphGeneric, morphURL) any non-ASCII character is a letter (0x80).

// the image of the characters that are not letters and are not in the code page: a control character, so the graphematics
// makes a one-character punctuation token of it
const BYTE UnknownSymbolImage = 0x1A;

BYTE gra_image(char32_t c, MorphLanguageEnum langua);

// a code point of the code page of the language for a byte of the alphabet tables (the inverse of gra_image)
char32_t gra_code_point(BYTE image, MorphLanguageEnum langua);

// a letter that is not in the code page: Unicode letters and combining marks
bool is_unicode_letter(char32_t c);
bool is_unicode_combining_mark(char32_t c);
bool is_unicode_latin_letter(char32_t c);
bool is_unicode_cyrillic_letter(char32_t c);

inline bool is_ascii_digit(char32_t c) { return c >= '0' && c <= '9'; }

// utf-8 -> code points; an invalid byte becomes U+FFFD
std::u32string utf8_to_u32(const std::string& s);
std::string u32_to_utf8(const char32_t* s, size_t len);
inline std::string u32_to_utf8(const std::u32string& s) { return u32_to_utf8(s.c_str(), s.length()); }
void append_utf8(std::string& s, char32_t c);

// the first code point of a valid utf-8 string and its length in bytes
char32_t utf8_first_char(const std::string& s, size_t& len);
char32_t utf8_last_char(const std::string& s);
size_t utf8_char_count(const std::string& s);

// s starts with the ASCII string prefix
bool u32_starts_with(const char32_t* s, const char* prefix);

// the upper case of the graphematics: the characters of the code page as RmlMakeUpper (the morphology), the others as
// Unicode (toupper_utf32)
std::string gra_make_upper(const std::string& utf8, MorphLanguageEnum langua);

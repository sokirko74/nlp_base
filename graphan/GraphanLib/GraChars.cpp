// ==========  This file is under  LGPL, the GNU Lesser General Public License
// ==========  Dialing Graphematical Module (www.aot.ru)

#include "GraChars.h"

#include <array>
#include <memory>
#include <mutex>


static bool uses_cp1251(MorphLanguageEnum langua) {
	return langua == morphRussian || langua == morphFioDisclosures;
}

namespace {
	// the tables of a language: the images of the code points of the Basic Multilingual Plane and the upper case of the images
	struct TLanguageChars {
		std::vector<int16_t> m_Images; // -1: not in the code page
		std::array<BYTE, 256> m_Upper;

		explicit TLanguageChars(MorphLanguageEnum langua) : m_Images(0x10000, -1) {
			bool cp1251 = uses_cp1251(langua);
			for (uint32_t c = 0; c < 0x10000; ++c) {
				int b = cp1251 ? unicode_to_cp1251(c) : unicode_to_cp1252(c);
				if (b >= 0) {
					m_Images[c] = (int16_t)b;
				}
			}
			for (size_t b = 0; b < 256; ++b) {
				std::string s(1, (char)b);
				RmlMakeUpper(s, langua);
				m_Upper[b] = (BYTE)s[0];
			}
		}
	};

	const TLanguageChars& GetLanguageChars(MorphLanguageEnum langua) {
		static std::array<std::unique_ptr<TLanguageChars>, 16> tables;
		static std::array<std::once_flag, 16> flags;
		size_t i = (size_t)langua & 15;
		std::call_once(flags[i], [&]() { tables[i] = std::make_unique<TLanguageChars>(langua); });
		return *tables[i];
	}
}


bool is_unicode_combining_mark(char32_t c) {
	return (c >= 0x0300 && c <= 0x036F)
		|| (c >= 0x0483 && c <= 0x0489) // Cyrillic
		|| (c >= 0x0591 && c <= 0x05C7) // Hebrew
		|| (c >= 0x064B && c <= 0x065F) // Arabic
		|| (c >= 0x1AB0 && c <= 0x1AFF)
		|| (c >= 0x1DC0 && c <= 0x1DFF)
		|| (c >= 0x20D0 && c <= 0x20FF)
		|| (c >= 0x2DE0 && c <= 0x2DFF) // Cyrillic
		|| (c >= 0xFE20 && c <= 0xFE2F);
}

bool is_unicode_latin_letter(char32_t c) {
	return ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z'))
		|| (c >= 0x00C0 && c <= 0x024F && c != 0x00D7 && c != 0x00F7)
		|| (c >= 0x0250 && c <= 0x02AF) // IPA
		|| (c >= 0x1D00 && c <= 0x1D7F) // phonetic extensions
		|| (c >= 0x1E00 && c <= 0x1EFF)
		|| (c >= 0x2C60 && c <= 0x2C7F)
		|| (c >= 0xA720 && c <= 0xA7FF)
		|| (c >= 0xAB30 && c <= 0xAB6F)
		|| (c >= 0xFB00 && c <= 0xFB06) // ligatures
		|| (c >= 0xFF21 && c <= 0xFF3A) || (c >= 0xFF41 && c <= 0xFF5A); // fullwidth
}

bool is_unicode_cyrillic_letter(char32_t c) {
	return (c >= 0x0400 && c <= 0x0481)
		|| (c >= 0x048A && c <= 0x052F)
		|| (c >= 0x1C80 && c <= 0x1C8F)
		|| (c >= 0xA640 && c <= 0xA66E)
		|| (c >= 0xA680 && c <= 0xA69D);
}

bool is_unicode_letter(char32_t c) {
	return is_unicode_latin_letter(c)
		|| is_unicode_cyrillic_letter(c)
		|| is_unicode_combining_mark(c)
		|| (c >= 0x02B0 && c <= 0x02FF) // modifier letters (the apostrophe U+02BC)
		|| (c >= 0x0370 && c <= 0x03FF && c != 0x037E && c != 0x0387 && c != 0x0375 && c != 0x0384 && c != 0x0385) // Greek
		|| (c >= 0x1F00 && c <= 0x1FFF) // Greek extended
		|| (c >= 0x0531 && c <= 0x0587) // Armenian
		|| (c >= 0x05D0 && c <= 0x05F2) // Hebrew
		|| (c >= 0x0620 && c <= 0x064A) || (c >= 0x066E && c <= 0x06D3) || (c >= 0x06FA && c <= 0x06FF) // Arabic
		|| (c >= 0x0900 && c <= 0x0D7F && c != 0x0964 && c != 0x0965) // Indic
		|| (c >= 0x0E01 && c <= 0x0E3A) || (c >= 0x0E40 && c <= 0x0E4E) // Thai
		|| (c >= 0x10A0 && c <= 0x10FF) // Georgian
		|| (c >= 0x1100 && c <= 0x11FF) // Hangul Jamo
		|| (c >= 0x1200 && c <= 0x135A) // Ethiopic
		|| (c >= 0x3041 && c <= 0x30FF && c != 0x30FB) // Hiragana, Katakana
		|| (c >= 0x3400 && c <= 0x4DBF) || (c >= 0x4E00 && c <= 0x9FFF) || (c >= 0xF900 && c <= 0xFAFF) // CJK
		|| (c >= 0xAC00 && c <= 0xD7A3) // Hangul
		|| (c >= 0x20000 && c <= 0x2FFFF); // CJK
}

static bool is_unicode_space(char32_t c) {
	return c == 0x00A0 || c == 0x1680 || (c >= 0x2000 && c <= 0x200D) || c == 0x2028 || c == 0x2029 || c == 0x202F
		|| c == 0x205F || c == 0x3000 || c == 0xFEFF;
}


BYTE gra_image(char32_t c, MorphLanguageEnum langua) {
	if (c < 0x80) {
		return (BYTE)c;
	}
	if (is_raw_utf8_language(langua)) {
		return 0x80;
	}
	if (c == 0x00A0) {
		// the no-break space is a space (its byte 0xA0 is a pseudo-graphic character of the tables, so "10 000" had
		// a punctuation mark between the numbers and MAPost failed)
		return ' ';
	}
	if (c < 0x10000) {
		int16_t b = GetLanguageChars(langua).m_Images[c];
		if (b >= 0) {
			return (BYTE)b;
		}
	}
	if (is_unicode_letter(c)) {
		return unknown_char_placeholder(langua);
	}
	if (is_unicode_space(c)) {
		return ' ';
	}
	return UnknownSymbolImage;
}

char32_t gra_code_point(BYTE image, MorphLanguageEnum langua) {
	if (image < 0x80 || is_raw_utf8_language(langua)) {
		return image;
	}
	return uses_cp1251(langua) ? cp1251_to_unicode(image) : cp1252_to_unicode(image);
}


std::u32string utf8_to_u32(const std::string& s) {
	std::u32string r;
	r.reserve(s.length());
	const unsigned char* p = (const unsigned char*)s.c_str();
	size_t len = s.length();
	size_t i = 0;
	while (i < len) {
		unsigned char c = p[i];
		if (c < 0x80) {
			r.push_back(c);
			i++;
			continue;
		}
		size_t n = 0;
		char32_t cp = 0;
		char32_t min_cp = 0;
		if (c >= 0xC2 && c <= 0xDF) { n = 1; cp = c & 0x1F; min_cp = 0x80; }
		else if (c >= 0xE0 && c <= 0xEF) { n = 2; cp = c & 0x0F; min_cp = 0x800; }
		else if (c >= 0xF0 && c <= 0xF4) { n = 3; cp = c & 0x07; min_cp = 0x10000; }
		// n continuation bytes, no overlong forms and no surrogates
		bool ok = n > 0;
		for (size_t k = 1; ok && k <= n; ++k) {
			if (i + k >= len || (p[i + k] & 0xC0) != 0x80) {
				ok = false;
			}
			else {
				cp = (cp << 6) | (p[i + k] & 0x3F);
			}
		}
		if (ok && (cp < min_cp || cp > 0x10FFFF || (cp >= 0xD800 && cp <= 0xDFFF))) {
			ok = false;
		}
		if (ok) {
			r.push_back(cp);
			i += n + 1;
		}
		else {
			r.push_back(0xFFFD);
			i++;
		}
	}
	return r;
}

void append_utf8(std::string& s, char32_t c) {
	if (c < 0x80) {
		s.push_back((char)c);
	}
	else if (c < 0x800) {
		s.push_back((char)(0xC0 | (c >> 6)));
		s.push_back((char)(0x80 | (c & 0x3F)));
	}
	else if (c < 0x10000) {
		s.push_back((char)(0xE0 | (c >> 12)));
		s.push_back((char)(0x80 | ((c >> 6) & 0x3F)));
		s.push_back((char)(0x80 | (c & 0x3F)));
	}
	else {
		s.push_back((char)(0xF0 | (c >> 18)));
		s.push_back((char)(0x80 | ((c >> 12) & 0x3F)));
		s.push_back((char)(0x80 | ((c >> 6) & 0x3F)));
		s.push_back((char)(0x80 | (c & 0x3F)));
	}
}

std::string u32_to_utf8(const char32_t* s, size_t len) {
	std::string r;
	r.reserve(len * 2);
	for (size_t i = 0; i < len; ++i) {
		append_utf8(r, s[i]);
	}
	return r;
}

static size_t utf8_sequence_length(unsigned char c) {
	if (c < 0x80) return 1;
	if ((c & 0xE0) == 0xC0) return 2;
	if ((c & 0xF0) == 0xE0) return 3;
	if ((c & 0xF8) == 0xF0) return 4;
	return 1;
}

char32_t utf8_first_char(const std::string& s, size_t& len) {
	if (s.empty()) {
		len = 0;
		return 0;
	}
	len = std::min(utf8_sequence_length((unsigned char)s[0]), s.length());
	auto u = utf8_to_u32(s.substr(0, len));
	return u.empty() ? 0 : u[0];
}

char32_t utf8_last_char(const std::string& s) {
	if (s.empty()) {
		return 0;
	}
	size_t i = s.length() - 1;
	while (i > 0 && ((unsigned char)s[i] & 0xC0) == 0x80) {
		i--;
	}
	auto u = utf8_to_u32(s.substr(i));
	return u.empty() ? 0 : u[0];
}

size_t utf8_char_count(const std::string& s) {
	size_t count = 0;
	for (unsigned char c : s) {
		if ((c & 0xC0) != 0x80) {
			count++;
		}
	}
	return count;
}

bool u32_starts_with(const char32_t* s, const char* prefix) {
	for (; *prefix; ++prefix, ++s) {
		if (*s != (char32_t)(unsigned char)*prefix) {
			return false;
		}
	}
	return true;
}

std::string gra_make_upper(const std::string& utf8, MorphLanguageEnum langua) {
	if (is_raw_utf8_language(langua)) {
		std::string r = utf8;
		return MakeUpperUtf8(r);
	}
	const auto& chars = GetLanguageChars(langua);
	std::string r;
	r.reserve(utf8.length());
	for (char32_t c : utf8_to_u32(utf8)) {
		int16_t b = (c < 0x10000) ? chars.m_Images[c] : -1;
		if (b >= 0) {
			append_utf8(r, gra_code_point(chars.m_Upper[(BYTE)b], langua));
		}
		else {
			append_utf8(r, (char32_t)toupper_utf32(c));
		}
	}
	return r;
}

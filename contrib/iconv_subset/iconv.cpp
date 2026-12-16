
#include <stdint.h>
#include <string.h>
#include <string>
#include "iconv.h"
#include <sstream>

typedef int conv_t;  // to compile iconv
typedef uint32_t ucs4_t;
const int RET_ILSEQ = 0;
const int RET_ILUNI = -1;
const int RET_TOOFEW = -2;
const int RET_TOOSMALL = -3;
#define RET_TOOFEW(n)       (-2-2*(n))
typedef int (*multibyte_to_widechar)(conv_t, ucs4_t*, const unsigned char*, size_t);
typedef int (*widechar_to_multibyte)(conv_t, unsigned char*, ucs4_t, size_t);
#include "lib/cp1251.h"
#include "lib/cp1252.h"
#include "lib/utf8.h"


static std::string convert_to_utf8(const std::string& single_byte_string, multibyte_to_widechar converter_to_wide) {
	std::string utf8_string(4 * single_byte_string.length(), ' ');
	unsigned char* buffer = (unsigned char*)&utf8_string[0];
	size_t buffer_offset = 0;
	for (size_t i = 0; i < single_byte_string.length(); ++i) {
		ucs4_t unicode_char;
		auto input = (const unsigned char*)(single_byte_string.c_str() + i);
		int result = converter_to_wide(
			0, 
			&unicode_char, 
			input,
			0);
		if (RET_ILSEQ == result) {
			std::string message = "cannot convert from single byte to wide char, ord=" +
				std::to_string((unsigned char)*input);
			throw convert_exception(message.c_str());
		}
		result = utf8_wctomb(0, buffer + buffer_offset, unicode_char, utf8_string.length() - buffer_offset);
		if (RET_ILUNI == result) {
			throw convert_exception("bad conversion: from wide char to utf8");
		}
		if (RET_TOOSMALL == result) {
			throw convert_exception("bad conversion: from wide char to utf8");
		}
		buffer_offset += result;
	}
	utf8_string.resize(buffer_offset);
	return utf8_string;
}

std::string convert_cp1251_to_utf8(const std::string& s) {
	return convert_to_utf8(s, cp1251_mbtowc);
}

std::string convert_cp1252_to_utf8(const std::string& s){
	return convert_to_utf8(s, cp1252_mbtowc);
}

static std::string convert_from_utf8(const char* utfstring, widechar_to_multibyte converter_from_wide,
	char placeholder = ' ', std::vector<std::pair<size_t, std::string>>* unknown = nullptr) {
	if (utfstring == nullptr) {
		return std::string();
	}
	size_t utfstring_len = strlen(utfstring);
	size_t utfstring_offset = 0;
	std::string single_byte_string(utfstring_len, ' ');
	unsigned char* output_buffer = (unsigned char*)&single_byte_string[0];
	size_t output_buffer_offset = 0;
	while(utfstring_offset < utfstring_len) {
		ucs4_t unicode_char;
		int count = utf8_mbtowc(0, 
							    &unicode_char, 
								(const unsigned char*)(utfstring + utfstring_offset),
								utfstring_len - utfstring_offset);
		size_t char_start = utfstring_offset;
		if (count <= 0) {
			// an invalid or incomplete utf-8 sequence (RET_ILSEQ, RET_TOOFEW): one byte is an unknown character
			// (before, the offset did not move and the output buffer overflowed)
			unicode_char = 0xFFFD;
			count = 1;
		}
		utfstring_offset += count;

		int result = converter_from_wide(0, 
					output_buffer + output_buffer_offset, 
					unicode_char, 
					single_byte_string.length() - output_buffer_offset);
		if (RET_ILSEQ == result) {
			throw convert_exception("cannot convert from wide to single_byte");
		}
		if (RET_ILUNI == result) {
			// the character does not exist in the single-byte encoding
			output_buffer[output_buffer_offset] = (unsigned char)placeholder;
			if (unknown) {
				unknown->emplace_back(output_buffer_offset, std::string(utfstring + char_start, count));
			}
		}
		output_buffer_offset += 1;
	}
	single_byte_string.resize(output_buffer_offset);
	return single_byte_string;
}

std::string convert_utf8_to_cp1251(const char* s) {
	return convert_from_utf8(s, cp1251_wctomb);
}

std::string convert_utf8_to_cp1252(const char* s) {
	return convert_from_utf8(s, cp1252_wctomb);
}

bool convert_utf8_to_cp1251_strict(const char* s, std::string& out) {
	std::vector<std::pair<size_t, std::string>> unknown;
	out = convert_from_utf8(s, cp1251_wctomb, ' ', &unknown);
	return unknown.empty();
}

bool convert_utf8_to_cp1252_strict(const char* s, std::string& out) {
	std::vector<std::pair<size_t, std::string>> unknown;
	out = convert_from_utf8(s, cp1252_wctomb, ' ', &unknown);
	return unknown.empty();
}


static int unicode_to_single_byte(uint32_t code_point, widechar_to_multibyte converter_from_wide) {
	unsigned char c;
	if (converter_from_wide(0, &c, code_point, 1) != 1) {
		return -1;
	}
	return c;
}

int unicode_to_cp1251(uint32_t code_point) {
	return unicode_to_single_byte(code_point, cp1251_wctomb);
}

int unicode_to_cp1252(uint32_t code_point) {
	return unicode_to_single_byte(code_point, cp1252_wctomb);
}

static uint32_t single_byte_to_unicode(unsigned char c, multibyte_to_widechar converter_to_wide) {
	ucs4_t code_point;
	if (converter_to_wide(0, &code_point, &c, 1) != 1) {
		return 0xFFFD;
	}
	return code_point;
}

uint32_t cp1251_to_unicode(unsigned char c) {
	return single_byte_to_unicode(c, cp1251_mbtowc);
}

uint32_t cp1252_to_unicode(unsigned char c) {
	return single_byte_to_unicode(c, cp1252_mbtowc);
}

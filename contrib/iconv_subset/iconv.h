#include <string>
#include <cstdint>
#include <vector>
#include <utility>

struct convert_exception : std::exception {
	std::string m_what;
	convert_exception(const char* what) : m_what(what) {

	}
	const char* what() const noexcept { return m_what.c_str(); }
};

extern std::string convert_cp1251_to_utf8(const std::string&);
extern std::string convert_cp1252_to_utf8(const std::string&);

extern std::string convert_utf8_to_cp1251(const char* s);
extern std::string convert_utf8_to_cp1252(const char* s);

// false if the string has a character that does not exist in the encoding (or an invalid utf-8 byte)
extern bool convert_utf8_to_cp1251_strict(const char* s, std::string& out);
extern bool convert_utf8_to_cp1252_strict(const char* s, std::string& out);

// one character: the byte of a code point in the encoding, -1 if the encoding has no such character
extern int unicode_to_cp1251(uint32_t code_point);
extern int unicode_to_cp1252(uint32_t code_point);
// one character: the code point of a byte of the encoding, 0xFFFD for the unused bytes
extern uint32_t cp1251_to_unicode(unsigned char c);
extern uint32_t cp1252_to_unicode(unsigned char c);

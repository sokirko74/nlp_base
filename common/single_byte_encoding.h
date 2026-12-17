#pragma once
#include  "base_types.h"
#include "../contrib/iconv_subset/iconv.h"
#include "vector"

// The single-byte encodings of the morphology dictionaries: cp1251 for Russian, cp1252 for German and English.
// The graphematics works on code points (graphan/GraphanLib/GraChars.h).

extern  bool is_english_upper(BYTE x);

extern  bool is_upper_consonant(BYTE x, MorphLanguageEnum Langua);

extern  bool is_english_alpha(BYTE x);

extern  bool is_alpha(BYTE x);
extern  bool is_lower_alpha(BYTE x, MorphLanguageEnum langua);
extern  bool is_upper_alpha(BYTE x, MorphLanguageEnum langua);

extern  BYTE ReverseChar(BYTE ch, MorphLanguageEnum langua);
extern std::string& RmlMakeUpper(std::string& word, MorphLanguageEnum langua);
extern std::string& RmlMakeLower(std::string& word, MorphLanguageEnum langua);
extern std::string& EngMakeUpper(std::string& word);   // ASCII letters only
extern std::string& EngMakeLower(std::string& word);   // ASCII letters only
extern bool is_alpha(BYTE x, MorphLanguageEnum langua);
// single-byte (cp1251/cp1252) check that all chars of word are letters of langua (or '-');
// cf. CheckLanguage(std::string), which expects utf8
extern bool CheckLanguageSingleByte(const char* word, MorphLanguageEnum langua);
extern bool IsRussian(const char* word);                // CheckLanguageSingleByte(word, morphRussian)
// a utf-8 word of the letters of langua in the alphabet of the morphology (or '-'), cf. CheckLanguageSingleByte
extern bool IsMorphAlphabetWord(const std::string& utf8, MorphLanguageEnum langua);
// the first character of a utf-8 word is an uppercase letter of langua in the alphabet of the morphology (a Latin
// capital letter is not capital for Russian), as the lemmatizer takes it
extern bool IsMorphAlphabetCapital(const std::string& utf8, MorphLanguageEnum langua);

// morphGeneric/morphURL texts are kept as raw utf8 bytes (no single-byte conversion, every byte >= 128 is a letter)
inline bool is_raw_utf8_language(MorphLanguageEnum langua) { return langua == morphGeneric || langua == morphURL; }
std::string convert_from_utf8(const char* utf8str, const MorphLanguageEnum langua);
std::string convert_to_utf8(const std::string& str, const MorphLanguageEnum langua);
// a word for the morphology: false if the word has a character that does not exist in the single-byte encoding of langua
bool convert_from_utf8_strict(const std::string& utf8, const MorphLanguageEnum langua, std::string& single_byte);


extern void ConvertJO2Je(std::string& src);
extern void ConvertJO2Je(char* src, size_t Length);
extern std::string ConvertASCIIToHtmlSymbols(const std::string& txt);


inline std::string _R(const char* buffer) {
	return convert_from_utf8(buffer, morphRussian);
}

inline std::string _R(const std::string& s) {
	return _R(s.c_str());
}


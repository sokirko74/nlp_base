#pragma once
#include "../common/utilit.h"
#include "../contrib/iconv_subset/iconv.h"

// The single-byte encodings of the morphology dictionaries: cp1251 for Russian, cp1252 for German and English.
// Only the binary lemmatizer (lemmatizer_base_lib) uses them, its interface is in utf-8, morph_wizard is in utf-8
// (CLemmatizer::CreateParadigmCollectionUtf8, CFormInfo::GetWordFormUtf8...).

extern  bool is_english_upper(BYTE x);

extern  bool is_upper_consonant(BYTE x, MorphLanguageEnum Langua);

extern  bool is_english_alpha(BYTE x);

extern  bool is_alpha(BYTE x);
extern  bool is_lower_alpha(BYTE x, MorphLanguageEnum langua);
extern  bool is_upper_alpha(BYTE x, MorphLanguageEnum langua);

extern  BYTE ReverseChar(BYTE ch, MorphLanguageEnum langua);
extern std::string& RmlMakeUpper(std::string& word, MorphLanguageEnum langua);
extern std::string& RmlMakeLower(std::string& word, MorphLanguageEnum langua);
extern bool is_alpha(BYTE x, MorphLanguageEnum langua);
// single-byte (cp1251/cp1252) check that all chars of word are letters of langua (or '-');
// cf. CheckLanguage(std::string), which expects utf8
extern bool CheckLanguageSingleByte(const char* word, MorphLanguageEnum langua);
extern bool IsRussian(const char* word);                // CheckLanguageSingleByte(word, morphRussian)
std::string convert_from_utf8(const char* utf8str, const MorphLanguageEnum langua);
std::string convert_to_utf8(const std::string& str, const MorphLanguageEnum langua);
// a word for the morphology: false if the word has a character that does not exist in the single-byte encoding of langua
bool convert_from_utf8_strict(const std::string& utf8, const MorphLanguageEnum langua, std::string& single_byte);


extern void ConvertJO2Je(std::string& src);
extern void ConvertJO2Je(char* src, size_t Length);


inline std::string _R(const char* buffer) {
	return convert_from_utf8(buffer, morphRussian);
}

inline std::string _R(const std::string& s) {
	return _R(s.c_str());
}


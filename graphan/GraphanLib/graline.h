// ==========  This file is under  LGPL, the GNU Lesser General Public License
// ==========  Dialing Graphematical Module (www.aot.ru)
// ==========  Copyright by Alexey Sokirko (1996-2001)
#pragma once

#include  "nlp_base/common/utilit.h"
#include  "nlp_base/common/gra_descr.h"

class CDictionary;

// The reference to an oborot article in the output files (.gra, .mapost): TITLE_SENSE of the Obor dictionary, the spaces
// replaced by '_', in utf-8 (без_сомнения_1). Unlike the unit number, it does not change when articles are added to the dictionary.
std::string GetOborotRef(const CDictionary* oborDic, int oborotNo);

// bits for CGraLine::m_AuxDescriptors
const uint16_t stSpace = 1;
const uint16_t stEOLN = 2;
const uint16_t stGrouped = 4;
const uint16_t stAbbreviation = 8;
const uint16_t stNotPrint = 16;
const uint16_t stParagraphChar = 64;
const uint16_t stEnglishName = 128;
const uint16_t stKeyModifier = 256;
const uint16_t stPunct = 512;
const uint16_t stElectronicAddress = 1024;
const uint16_t stTextAreaEnd = 2048;
const uint16_t stSingleSpaceAfter = 4096;
const uint16_t stIdent = 8192;
const uint16_t stParagraphTag = 8192 * 2;
const uint16_t stPageBreak = 8192 * 4;

// markup inserted by DDC into the text for the graphematics: control characters, since they must
// not occur in a text (XML 1.0 forbids them, DDC replaces them by spaces in the texts)
const char TextAreaEndMarker = '\x02';   // the end of a text area
const char PageBreakMarker = '\x03';     // a page break, followed by the page number: "\x03" "13"


const uint32_t UnknownPageNumber = 0xffffffff;

class CGraphmatFile;


struct CGraphemOborot {
    std::string m_UnitStr;
    uint16_t m_UnitNo;
    // статья имеет RESTR = fixed !
    bool m_bFixedFet;
    std::vector<uint16_t> m_TokenIds;

    bool operator==(const std::string &s) {
        return s == m_UnitStr;
    };
};


class CGraLine {

    // the token and its upper case (gra_make_upper) in utf-8
    std::string m_Token;
    std::string m_TokenUpper;
    // the number of characters (code points) of m_Token
    uint32_t m_CharCount;
    // длина  строки с учетом табуляции (screen length) и разрядки
    // Длина каждого конца строк - один символ.
    BYTE m_TokenScreenLength;

    uint64_t m_Descriptors : 60;
    MorphLanguageEnum m_Language : 4;
    uint16_t m_AuxDescriptors;

    uint32_t m_InputOffset;

    // memory optimization
    short m_OborotNo;

    bool is_latin_alpha(int ch) const;

    void InitWordsAndNumbers(bool b_force_to_rus);
public:

    CGraLine();

    // the number of characters (code points) of the token
    BYTE GetTokenLength() const;
    BYTE GetLettersCount() const;

    // utf-8
    const std::string& GetToken() const;
    const std::string& GetTokenUpper() const;
    const std::string& GetTokenUtf8() const;
    const std::string& GetTokenUpperUtf8() const;

    // the first character of the token and the images (gra_image) of the first and the last characters
    char32_t GetFirstChar() const;
    BYTE GetFirstImage() const;
    BYTE GetLastImage() const;

    BYTE GetScreenLength() const;

    uint32_t GetInputOffset() const;

    uint64_t GetDescriptors() const;

    
    // we leave these function in the header, since VC doesn't want to make them inline
    bool IsSpace() const;

    bool IsEOLN() const;

    bool IsSoft() const;

    bool IsPunct() const;

    bool IsIdent() const;

    bool IsEnglishName() const;

    bool IsGrouped() const;

    bool IsAbbreviation() const;

    bool IsParagraphChar() const;

    bool IsPageBreak() const;

    bool IsTextAreaEnd() const;

    bool IsElectronicAddress() const;

    bool IsParagraphTag() const;

    bool IsKeyModifier() const;

    bool IsChar(int c) const;

    bool IsAsterisk() const;

    bool HasSingleSpaceAfter() const;

    bool IsNotPrint() const;

    bool IsString(const std::string &) const;

    bool IsUpperString(const std::string&) const;

    bool IsOneOfUpperStrings(const std::vector<std::string>& v) const;

    int ToInt() const;

    bool HasMacroSyntaxDelimiter() const;

    bool IsWordOrNumberOrAbbr() const;

    void SetParagraphChar();

    void SetParagraphTag();

    void SetKeyModifier();

    void SetSingleSpaceAfter();

    void Initialize(MorphLanguageEnum l, size_t offset);

    void SetElectronicAddress();

    void SetEnglishName();

    void DelDes(Descriptors d);

    void SetDes(Descriptors d);

    bool HasDes(Descriptors d) const;

    void MakeSpaces(size_t SpacesLength);

    void AddStatus(uint16_t add_state);

    void AppendToken(const CGraLine &L);

    bool IsSingleSpaceToDelete() const;

    void SetOborot(short oborotNo, bool fixed);

    std::string GetGraphematicalLine(const CDictionary* oborDic) const;

    void InitNonContextDescriptors(bool _force_to_rus);

    bool IsBulletWord() const;
    bool IsOneAlpha() const;
    bool IsComma() const;
    bool FirstUpper() const;
    // the case of an image (gra_image)
    bool is_lowercase(int ch) const;
    bool is_uppercase(int ch) const;
    // the case of a character
    bool is_lowercase_char(char32_t c) const;
    bool is_uppercase_char(char32_t c) const;
    bool ReadEolns(const char32_t* in_str);
    bool ReadSpaces(const char32_t* in_str, int tab_size);
    void SetToken(short status, const char32_t* s, size_t len, BYTE screen_len=0);
    void SetStatus(short status);
    MorphLanguageEnum GetTokenLanguage() const;
    short  GetOborotNo() const;
    static std::string GetStringByDescriptors(uint64_t descriptors);
};

// ==========  This file is under  LGPL, the GNU Lesser General Public License
// ==========  Dialing Graphematical Module (www.aot.ru)
// ==========  Copyright by Alexey Sokirko (1996-2001)

#include "StdGraph.h"
#include  "nlp_base/common/gra_descr.h"
#include  "nlp_base/common/single_byte_encoding.h"
#include  "graline.h"
#include  "GraphmatFile.h"
#include "GraphanDicts.h"
#include "GraChars.h"


CGraLine::CGraLine() {
    m_AuxDescriptors = 0;
    m_Descriptors = 0;
    m_CharCount = 0;
    m_TokenScreenLength = 0;
    m_InputOffset = 0;
    m_OborotNo = -1;
    m_Language = morphUnknown;
};

BYTE CGraLine::GetTokenLength() const { 
    return (BYTE)m_CharCount;
};

BYTE CGraLine::GetLettersCount() const {
    return (BYTE)m_CharCount;
};

const std::string& CGraLine::GetToken() const { 
    return m_Token;
};

const std::string& CGraLine::GetTokenUtf8() const {
    return m_Token;
};

const std::string& CGraLine::GetTokenUpperUtf8() const {
    return m_TokenUpper;
};

char32_t CGraLine::GetFirstChar() const {
    size_t len;
    return utf8_first_char(m_Token, len);
}

BYTE CGraLine::GetFirstImage() const {
    return gra_image(GetFirstChar(), m_Language);
}

BYTE CGraLine::GetLastImage() const {
    return gra_image(utf8_last_char(m_Token), m_Language);
}

void CGraLine::SetStatus(short status) {
    m_AuxDescriptors = status;
}

bool CGraLine::IsSpace() const { 
    return (m_AuxDescriptors & stSpace) != 0; 
};

bool CGraLine::IsEOLN() const {
    return (m_AuxDescriptors & stEOLN) != 0; 
};

bool CGraLine::IsSoft() const {
    return IsSpace() || IsEOLN(); 
};

bool CGraLine::IsPunct() const {
    return (m_AuxDescriptors & stPunct) != 0; 
};

const std::string& CGraLine::GetTokenUpper() const {
    return m_TokenUpper;
};

void CGraLine::Initialize(MorphLanguageEnum l, size_t offset) {
    assert(l < 16); // see bit field  optimization
    m_Language = l;
    m_InputOffset = offset;
    m_TokenScreenLength = 0;
}

BYTE CGraLine::GetScreenLength() const { 
    // "\t" => 8 
    // "\r\n" -> 1
    return m_TokenScreenLength; 
};

uint32_t CGraLine::GetInputOffset() const { 
    return m_InputOffset; 
};

uint64_t CGraLine::GetDescriptors() const { 
    return m_Descriptors; 
};

bool CGraLine::HasMacroSyntaxDelimiter() const {
    return (m_Descriptors
            & (_QM(CS_Undef)
               | _QM(CS_Simple)
               | _QM(CS_Parent)
               | _QM(CS_Heading)
               | _QM(CS_Explan)
            )
           ) > 0;
};

bool CGraLine::IsWordOrNumberOrAbbr() const {
    return
            (m_Descriptors
             & (_QM (ORLE)
                | _QM (OLLE)
                | _QM (ODigits)
                | _QM (ONumChar)
                | _QM (OAbbr1) //  Dr
             )
            ) != 0;
}


bool CGraLine::IsSingleSpaceToDelete() const {
    return (GetTokenLength() == 1)
           && (GetFirstImage() == ' ') // we delete only space, leaving alone tabulations
           && (m_AuxDescriptors == stSpace); // this line means that there is no other meaning for this
    // space, for example, it prevents to consider a converted "</p" to be deleted
};


void CGraLine::MakeSpaces(size_t spaces_count) {
    m_Descriptors = _QM(ODel) | _QM(OSpc);
    m_AuxDescriptors = stSpace;
    m_TokenScreenLength = (BYTE)spaces_count;
    m_Token = std::string(spaces_count, ' ');
    m_CharCount = (uint32_t)spaces_count;
    m_TokenUpper = m_Token;
};


int CGraLine::ToInt() const {
    return atoi(m_Token.c_str());
};

bool CGraLine::IsBulletWord() const
{
    return HasDes(ODigits) || IsOneAlpha();
};

bool CGraLine::IsNotPrint() const {
    return (m_AuxDescriptors & stNotPrint) != 0;
};

bool CGraLine::IsEnglishName() const {
    return (m_AuxDescriptors & stEnglishName) != 0;
};

bool  CGraLine::IsOneAlpha() const
{
    return  ((HasDes(ORLE) || HasDes(OLLE)) && (GetTokenLength() == 1))
        || ((GetTokenLength() == 1) && is_latin_alpha(GetFirstImage()));
};

bool  CGraLine::IsComma() const
{
    return m_Token == ",";
};


bool  CGraLine::FirstUpper() const
{
    return  HasDes(OUp) || HasDes(OUpLw);
};


bool CGraLine::IsIdent() const {
    return (m_AuxDescriptors & stIdent) != 0;
};;

bool CGraLine::IsGrouped() const {
    return (m_AuxDescriptors & stGrouped) != 0;
};

bool CGraLine::IsAbbreviation() const {
    return (m_AuxDescriptors & stAbbreviation) != 0;
};

bool CGraLine::IsParagraphChar() const {
    return (m_AuxDescriptors & stParagraphChar) != 0;
};

bool CGraLine::IsPageBreak() const {
    return (m_AuxDescriptors & stPageBreak) != 0;
};

bool CGraLine::IsTextAreaEnd() const {
    return (m_AuxDescriptors & stTextAreaEnd) != 0;
};

bool CGraLine::IsParagraphTag() const {
    return (m_AuxDescriptors & stParagraphTag) != 0;
};

bool CGraLine::IsKeyModifier() const {
    return (m_AuxDescriptors & stKeyModifier) != 0;
};

bool CGraLine::IsElectronicAddress() const {
    return (m_AuxDescriptors & stElectronicAddress) != 0;
};

// c is an image (gra_image), e.g. an ASCII character
bool CGraLine::IsChar(int c) const {
    return m_CharCount == 1 && GetFirstImage() == c;
};

bool CGraLine::is_lowercase(int ch) const
{
    if (is_raw_utf8_language(m_Language))
        return is_generic_lower((BYTE)ch);
    if (m_Language == morphGerman)
        return is_german_lower(ch);
    else
        return is_russian_lower(ch) || is_english_lower(ch);

};

bool CGraLine::is_uppercase(int ch) const
{
    if (is_raw_utf8_language(m_Language))
        return is_generic_upper((BYTE)ch);
    if (m_Language == morphGerman)
        return is_german_upper(ch);
    else
        return is_russian_upper(ch) || is_english_upper(ch);

};

bool CGraLine::IsAsterisk() const {
    return IsChar((unsigned char) '*') || IsChar(149);
};

bool CGraLine::HasSingleSpaceAfter() const { return (m_AuxDescriptors & stSingleSpaceAfter) > 0; };


bool CGraLine::IsString(const std::string& s) const {
    return s == m_Token;
};

bool CGraLine::IsUpperString(const std::string& s) const {
    return s == m_TokenUpper;
}

bool CGraLine::IsOneOfUpperStrings(const std::vector<std::string>& v) const {
    for (const auto& s : v) {
        if (s == m_TokenUpper) {
            return true;
        }
    }
    return false;
}


void CGraLine::SetParagraphChar() {
    m_AuxDescriptors |= stParagraphChar;
};

void CGraLine::SetParagraphTag() {
    m_AuxDescriptors |= stParagraphTag;
};

void CGraLine::SetKeyModifier() {
    m_AuxDescriptors |= stKeyModifier;
};

void CGraLine::SetElectronicAddress() {
    m_AuxDescriptors |= stElectronicAddress;
};


void CGraLine::SetSingleSpaceAfter() {
    m_AuxDescriptors |= stSingleSpaceAfter;
};


void CGraLine::SetEnglishName() {
    m_AuxDescriptors |= stEnglishName;
};

void CGraLine::DelDes(Descriptors d) {
    m_Descriptors &= ~(_QM(d));
};


void CGraLine::SetDes(Descriptors d) {
    m_Descriptors |= _QM(d);
};

bool CGraLine::HasDes(Descriptors d) const {
    return (m_Descriptors & _QM(d)) > 0;
};


void CGraLine::AddStatus(uint16_t add_state) {
    m_AuxDescriptors |= add_state;
};

void CGraLine::AppendToken(const CGraLine &t) {
    m_Token += t.m_Token;
    m_TokenUpper += t.m_TokenUpper;
    m_CharCount += t.m_CharCount;
    m_TokenScreenLength += t.m_TokenScreenLength;
};




bool CGraLine::ReadEolns(const char32_t* in_str) {
    assert (m_TokenScreenLength == 0);
    size_t len = 0;
    while (in_str[len] == '\r' && in_str[len + 1] == '\n' && len + 1 < CriticalTokenLength)
    {
        len += 2;
        m_TokenScreenLength++;
    }
    if (len == 0) {
        while (in_str[len] == '\n' && len < CriticalTokenLength)
        {
            len++;
        }
    }
    if (len == 0) {
        while (in_str[len] == '\r' && len < CriticalTokenLength)
        {
            len++;
        }
    }
    if (len > 0) {
        SetToken(stEOLN, in_str, len);
        return true;
    }
    return false;
}

bool CGraLine::ReadSpaces(const char32_t* in_str, int tab_size) {
    assert(m_TokenScreenLength == 0);
    size_t len = 0;
    while (isnspace(gra_image(in_str[len], m_Language))) {
        len++;
        m_TokenScreenLength += (in_str[len] == '\t') ? tab_size : 1;
    }
    if (len > 0) {
        SetToken(stSpace, in_str, len);
        return true;
    }
    return false;
}

void CGraLine::SetToken(short status, const char32_t* s, size_t len, BYTE screen_len) {
    assert(len > 0);
    if (len >= CriticalTokenLength) {
        len = CriticalTokenLength;
    }
    m_Token = u32_to_utf8(s, len);
    m_CharCount = (uint32_t)len;
    m_TokenUpper = gra_make_upper(m_Token, m_Language);
    m_AuxDescriptors |= status;
    if (screen_len > 0)
        m_TokenScreenLength = screen_len;
    else if (m_TokenScreenLength == 0) {
        m_TokenScreenLength = len;
    }
}


void CGraLine::SetOborot(short oborotNo, bool bFixed) {
    m_OborotNo = oborotNo;
    if (m_OborotNo != -1 && bFixed) {
        SetDes(OFixedOborot);
    }
    else {
        DelDes(OFixedOborot);
    }
}

short  CGraLine::GetOborotNo() const {
    return m_OborotNo;
}

std::string CGraLine::GetStringByDescriptors(uint64_t descriptors) {
    std::string s;
    for (int l = 0; l < NumberOfGraphematicalDescriptors; l++) {
        if ((descriptors & _QM(l)) > 0)
        {
            if (!s.empty()) {
                s.append(" ");
            }
            s.append(GetDescriptorStr((Descriptors)l));
        };
    }
    return s;

}

std::string GetOborotRef(const CDictionary* oborDic, int oborotNo) {
    if (oborDic == nullptr || oborotNo < 0 || oborotNo >= (int)oborDic->GetUnitsSize()) {
        return Format("%i", oborotNo);
    }
    std::string title = oborDic->GetEntryStr(oborotNo);
    for (auto& ch : title) {
        if (ch == ' ') ch = '_';
    }
    return Format("%s_%i", title.c_str(), oborDic->GetUnitMeanNum(oborotNo));
}


// the characters of the graphematical lines for a space, a tabulation and an end of line (the bytes of cp1251 and
// cp1252 GraphematicalSPACE, GraphematicalTAB and GraphematicalEOLN)
const char32_t GraphematicalSpaceChar = 0x00A0;
const char32_t GraphematicalTabChar = 0x0010;
const char32_t GraphematicalEolnChar = 0x00B6;

std::string CGraLine::GetGraphematicalLine(const CDictionary* oborDic) const
{
    std::string result;

    if (!IsSoft())
    {
        if (!IsNotPrint())
        {
            result.append(m_Token);
        }
        else {
            append_utf8(result, GraphematicalSpaceChar);
        }
    }
    else
    {
        for (char32_t c : utf8_to_u32(m_Token))
            switch (gra_image(c, m_Language))
            {
            case ' ': append_utf8(result, GraphematicalSpaceChar); break;
            case '\t': append_utf8(result, GraphematicalTabChar); break;
            case '\n': append_utf8(result, GraphematicalEolnChar); break;
            case '\r':  break;
            default: assert(false); break;
            };
    };

    result += Format("\t%zu %zu\t ", (size_t)GetInputOffset(), (size_t)GetTokenLength());

    result += GetStringByDescriptors(GetDescriptors());
    if (m_OborotNo != -1)
    {
        result.append(" EXPR=" + GetOborotRef(oborDic, m_OborotNo));
    }

    if (IsParagraphTag())
    {
        result.append(" PARTAG");
    }
    return result;
};

bool CGraLine::is_latin_alpha(int ch) const
{
    if (is_raw_utf8_language(m_Language))
        return is_generic_alpha((BYTE)ch);
    if (m_Language == morphGerman)
        return is_german_alpha(ch);
    else
        return is_english_alpha(ch);
};

// в первой строке находятся латинские буквы, который могут быть заменены на
// русские
const static std::u32string latin_chars = U"AaEe3KkMHOoPpCcyXxuT";

// во второй строке находятся русские
const static std::u32string russian_chars = U"АаЕеЗКкМНОоРрСсуХхиТ";


static char32_t force_rus_char(char32_t ch)
{
    size_t i = latin_chars.find(ch);

    if (i == std::u32string::npos) return 0;

    return russian_chars[i];
}



static std::u32string force_to_rus(const std::u32string& s)
{
    std::u32string res;
    for (char32_t ch : s) {
        if (ch < 128 && is_english_alpha((BYTE)ch)) {
            ch = force_rus_char(ch);
            if (ch == 0)
                return U"";
        }
        res += ch;
    }
    return res;
}

// the case of a character: the image (gra_image), Unicode for the letters that are not in the code page
bool CGraLine::is_lowercase_char(char32_t c) const {
    BYTE image = gra_image(c, m_Language);
    if (image == unknown_char_placeholder(m_Language) && !is_raw_utf8_language(m_Language))
        return toupper_utf32(c) != c;
    return is_lowercase(image);
}

bool CGraLine::is_uppercase_char(char32_t c) const {
    BYTE image = gra_image(c, m_Language);
    if (image == unknown_char_placeholder(m_Language) && !is_raw_utf8_language(m_Language))
        return tolower_utf32(c) != c;
    return is_uppercase(image);
}

void CGraLine::InitWordsAndNumbers(bool b_force_to_rus) {
    bool	fl_ra = false,  /* rus alpha */
        fl_la = false,  /* lat alpha */
        fl_lw = false,  /* lower alpha */
        fl_up = false,  /* upper alpha */
        fl_decimal_number = false;

    const std::u32string token = utf8_to_u32(m_Token);
    const char32_t first_char = token[0];

    bool has_hyphen = false;
    for (char32_t c32 : token)
    {
        BYTE c = gra_image(c32, m_Language);
        if (c == Apostrophe) continue;
        if (c == cHyphenChar) has_hyphen = true;
        if (c == unknown_char_placeholder(m_Language) && !is_raw_utf8_language(m_Language))
        {
            // a letter that is not in the code page (e.g. Greek or "é" in a Russian text, a stress mark)
            if (is_unicode_combining_mark(c32))
                ;
            else if (is_unicode_latin_letter(c32))
                fl_la = true;
            else if (m_Language == morphRussian)
                fl_ra = true;
            else
                fl_la = true;
        }
        else if (m_Language == morphRussian)
        {
            if (is_russian_alpha(c))
                fl_ra = true;
            else
                if (is_latin_alpha(c))
                    fl_la = true;
        }
        else
            fl_la = fl_la || is_latin_alpha(c);

        fl_decimal_number = fl_decimal_number || isdigit(c);

        if ((m_Language != morphGerman)
            || ((c != szlig) // ignore these symbols, they are equal in uppercase an in lowercase
                && (c != Nu)
                )
            )
        {
            fl_lw = fl_lw || is_lowercase_char(c32);
            fl_up = fl_up || is_uppercase_char(c32);
        };

    }

    if (!fl_decimal_number && (fl_ra || fl_la))
    {
        // встретились русские и латинские буквы, 
        // но нет дефиса, чтобы не трогать "IP-адрес"
        if (fl_ra && fl_la && !has_hyphen)
            if (!b_force_to_rus) // если не надо приводить к русскому алфавиту
                SetDes(OUnk); // установить дескриптор "вопрос"
            else // попробовать привести слово к русскому алфав.
            {
                auto s = force_to_rus(token);
                if (s.empty()) {
                    SetDes(OUnk);
                }
                else {
                    SetDes(ORLE);
                    SetToken(0, s.c_str(), s.length());
                }
            }
        else
            if (fl_ra)
                SetDes(ORLE);
            else
                SetDes(OLLE);

        if (fl_lw && !fl_up)
            SetDes(OLw);

        if (!fl_lw && fl_up)
            SetDes(OUp);

        if (fl_lw && is_uppercase_char(first_char))
            SetDes(OUpLw);
    }

    if ((first_char == '\'') && m_CharCount == 1)
    {
        SetDes(ODel);
        SetDes(OPun);
    };


    if ((fl_decimal_number && !fl_la && !fl_ra))
        SetDes(ODigits);

    if (fl_decimal_number && (fl_ra || fl_la)) SetDes(ONumChar);

    {
        size_t hyphen_index = token.find(U'-');
        size_t end = (hyphen_index == std::u32string::npos) ? token.length() : hyphen_index;
        auto end1 = token.substr(0, end).find_first_not_of(U"ivxclIVXCL");
        if (end1 == std::u32string::npos && token.length() - end <= 3) {
            //Павла I-го
            SetDes(ORoman);
        }
    }

    if (GetDescriptors() == 0) SetDes(OUnk);
}

void CGraLine::InitNonContextDescriptors(bool b_force_to_rus)
{
    if (IsSpace())
    {
        SetDes(ODel);
        SetDes(OSpc);
    }
    else if (IsEOLN())
    {
        SetDes(ODel);
        SetDes(OEOLN);
    }
    else if (IsIdent())
    {
        SetDes(ONumChar);
    }
    else if (IsElectronicAddress())
    {
        SetDes(OElectAddr);
        SetDes(ONumChar);
    }
    else if (IsNotPrint())
    {
        SetDes(ODel);
        if (IsParagraphChar())
            SetDes(OParagraph);
        else
            SetDes(ONil);
    }
    else if (IsPunct())
    {
        SetDes(OPun);

        BYTE first = GetFirstImage();
        int BracketClassNo = isbracket(first);

        if (BracketClassNo)
            SetDes((BracketClassNo == 1) ? OOpn : OCls);
        else
            if (first == cHyphenChar)
                SetDes(OHyp);

        if (m_CharCount > 1)
            SetDes(OPlu);
    }
    else {
        InitWordsAndNumbers(b_force_to_rus);
    }
}

MorphLanguageEnum CGraLine::GetTokenLanguage() const
{
    if (HasDes(ORLE))
        return morphRussian;
    else
        if (HasDes(OLLE))
        {
            if (m_Language == morphGerman)
                return morphGerman;
            else
                return morphEnglish;

        }
        else
            return morphUnknown;
};



#include "single_byte_encoding.h"
#include <assert.h>
#include <stdint.h>
#include <string.h>


// windows-1251 Russian
const BYTE UpperJO = (BYTE)168;
const BYTE LowerJO = (BYTE)184;
const BYTE RussianUpperA = 192;
const BYTE RussianUpperE = 197;
const BYTE RussianLowerA = 224;
const BYTE RussianLowerE = 229;

// windows-1252  (ISO/IEC 8859-1)
const BYTE Azirkun = 194;
const BYTE Auml = 196;
const BYTE Ccedille = 199;
const BYTE Egravis = 200;
const BYTE Eakut = 201;
const BYTE Ezirkun = 202;
const BYTE Ntilda = 209;
const BYTE Ozirkun = 212;
const BYTE Ouml = 214;
const BYTE Uzirkun = 219;
const BYTE Uuml = 220;
const BYTE agrave = 224;
const BYTE azirkun = 226;
const BYTE auml = 228;
const BYTE ccedille = 231;
const BYTE egrave = 232;
const BYTE eacute = 233;
const BYTE ezirkun = 234;
const BYTE ntilda = 241;
const BYTE ozirkun = 244;
const BYTE ouml = 246;
const BYTE uzirkun = 251;
const BYTE uuml = 252;


const uint16_t RusUpper = 2;
const uint16_t RusLower = 4;
const uint16_t GerUpper = 8;
const uint16_t GerLower = 16;
const uint16_t EngUpper = 32;
const uint16_t EngLower = 64;
const uint16_t LatinVowel = 2048;
const uint16_t RussianVowel = 4096;
const uint16_t URL_CHAR = 8192;


const uint16_t ASCII[256] = {
	/*null (nul)*/                                     0,
	/*start of heading (soh)*/                         0,
	/*start of text (stx)*/                            0,
	/*end of text (etx)*/                              0,
	/*end of transmission (eot)*/                      0,
	/*enquiry (enq)*/                                  0,
	/*acknowledge (ack)*/                              0,
	/*bell (bel)*/                                     0,
	/*backspace (bs)*/                                 0,
	/*character tabulation (ht)*/                      0,
	/*line feed (lf)*/                                 0,
	/*line tabulation (vt)*/                           0,
	/*form feed (ff)*/                                 0,
	/*carriage return (cr)*/                           0,
	/*shift out (so)*/                                 0,
	/*shift in (si)*/                                  0,
	/*datalink escape (dle)*/                          0,
	/*device control one (dc1)*/                       0,
	/*device control two (dc2)*/                       0,
	/*device control three (dc3)*/                     0,
	/*device control four (dc4)*/                      0,
	/*negative acknowledge (nak)*/                     0,
	/*syncronous idle (syn)*/                          0,
	/*end of transmission block (etb)*/                0,
	/*cancel (can)*/                                   0,
	/*end of medium (em)*/                             0,
	/*substitute (sub)*/                               0,
	/*escape (esc)*/                                   0,
	/*file separator (is4)*/                           0,
	/*group separator (is3)*/                          0,
	/*record separator (is2)*/                         0,
	/*unit separator (is1)*/                           0,
	/*space ' '*/                                      0,
	/*exclamation mark '!'*/                           URL_CHAR,
	/*quotation mark '"'*/                             0,
	/*number sign '#'*/                                0,
	/*dollar sign '$'*/                                URL_CHAR,
	/*percent sign '%'*/                               URL_CHAR,
	/*ampersand '&'*/                                  URL_CHAR,
	/*apostrophe '''*/                                 RusUpper | RusLower, // твердый знак в виде апострофа
	/*left parenthesis '('*/                           URL_CHAR,
	/*right parenthesis ')'*/                          URL_CHAR,
	/*asterisk '*'*/                                   URL_CHAR,
	/*plus sign '+'*/                                  URL_CHAR,
	/*comma ','*/                                      URL_CHAR,
	/*hyphen-minus '-'*/                               URL_CHAR,
	/*full stop '.'*/                                  URL_CHAR,
	/*solidus '/'*/                                    URL_CHAR,
	/*digit zero '0'*/                                 URL_CHAR,
	/*digit one '1'*/                                  URL_CHAR,
	/*digit two '2'*/                                  URL_CHAR,
	/*digit three '3'*/                                URL_CHAR,
	/*digit four '4'*/                                 URL_CHAR,
	/*digit five '5'*/                                 URL_CHAR,
	/*digit six '6'*/                                  URL_CHAR,
	/*digit seven '7'*/                                URL_CHAR,
	/*digit eight '8'*/                                URL_CHAR,
	/*digit nine '9'*/                                 URL_CHAR,
	/*colon ':'*/                                      URL_CHAR,
	/*semicolon ';'*/                                  URL_CHAR,
	/*less-than sign '<'*/                             0,
	/*equals sign '='*/                                URL_CHAR,
	/*greater-than sign '>'*/                          0,
	/*question mark '?'*/                              URL_CHAR,
	/*commercial at '@'*/                              URL_CHAR,
	/*latin capital letter a 'A'*/                     GerUpper | EngUpper | LatinVowel,
	/*latin capital letter b 'B'*/                     GerUpper | EngUpper,
	/*latin capital letter c 'C'*/                     GerUpper | EngUpper,
	/*latin capital letter d 'D'*/                     GerUpper | EngUpper,
	/*latin capital letter e 'E'*/                     GerUpper | EngUpper | LatinVowel,
	/*latin capital letter f 'F'*/                     GerUpper | EngUpper,
	/*latin capital letter g 'G'*/                     GerUpper | EngUpper,
	/*latin capital letter h 'H'*/                     GerUpper | EngUpper,
	/*latin capital letter i 'I'*/                     GerUpper | EngUpper | LatinVowel,
	/*latin capital letter j 'J'*/                     GerUpper | EngUpper,
	/*latin capital letter k 'K'*/                     GerUpper | EngUpper,
	/*latin capital letter l 'L'*/                     GerUpper | EngUpper,
	/*latin capital letter m 'M'*/                     GerUpper | EngUpper,
	/*latin capital letter n 'N'*/                     GerUpper | EngUpper,
	/*latin capital letter o 'O'*/                     GerUpper | EngUpper | LatinVowel,
	/*latin capital letter p 'P'*/                     GerUpper | EngUpper,
	/*latin capital letter q 'Q'*/                     GerUpper | EngUpper,
	/*latin capital letter r 'R'*/                     GerUpper | EngUpper,
	/*latin capital letter s 'S'*/                     GerUpper | EngUpper,
	/*latin capital letter t 'T'*/                     GerUpper | EngUpper,
	/*latin capital letter u 'U'*/                     GerUpper | EngUpper | LatinVowel,
	/*latin capital letter v 'V'*/                     GerUpper | EngUpper,
	/*latin capital letter w 'W'*/                     GerUpper | EngUpper,
	/*latin capital letter x 'X'*/                     GerUpper | EngUpper,
	/*latin capital letter y 'Y'*/                     GerUpper | EngUpper,
	/*latin capital letter z 'Z'*/                     GerUpper | EngUpper,
	/*left square bracket '['*/                        0,
	/*reverse solidus '\'*/                            0,
	/*right square bracket ']'*/                       0,
	/*circumflex accent '^'*/                          0,
	/*low line '_'*/                                   0,
	/*grave accent '`'*/                               0,
	/*latin small letter a 'a'*/                       GerLower | EngLower | LatinVowel | URL_CHAR,
	/*latin small letter b 'b'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter c 'c'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter d 'd'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter e 'e'*/                       GerLower | EngLower | LatinVowel | URL_CHAR,
	/*latin small letter f 'f'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter g 'g'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter h 'h'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter i 'i'*/                       GerLower | EngLower | LatinVowel | URL_CHAR,
	/*latin small letter j 'j'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter k 'k'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter l 'l'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter m 'm'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter n 'n'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter o 'o'*/                       GerLower | EngLower | LatinVowel | URL_CHAR,
	/*latin small letter p 'p'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter q 'q'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter r 'r'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter s 's'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter t 't'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter u 'u'*/                       GerLower | EngLower | LatinVowel | URL_CHAR,
	/*latin small letter v 'v'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter w 'w'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter x 'x'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter y 'y'*/                       GerLower | EngLower | URL_CHAR,
	/*latin small letter z 'z'*/                       GerLower | EngLower | URL_CHAR,
	/*left curly bracket '{'*/                         0,
	/*vertical line '|'*/                              0,
	/*right curly bracket '}'*/                        0,
	/*tilde '~'*/                                      0,
	/*delete ''*/                                     0,
	/*padding character (pad) '_'*/                    0,
	/*high octet preset (hop) '_'*/                    0,
	/*break permitted here (bph) '''*/                 0,
	/*no break here (nbh) '_'*/                        0,
	/*index (ind) '"'*/                                0,
	/*next line (nel) ':'*/                            0,
	/*start of selected area (ssa) '+'*/               0,
	/*end of selected area (esa) '+'*/                 0,
	/*character tabulation std::set (hts) '_'*/             0,
	/*character tabulation with justification (htj) '%'*/ 0,
	/*line tabulation std::set (vts) '_'*/                  0,
	/*partial line forward (pld) '<'*/                 0,
	/*partial line backward (plu) '_'*/                0,
	/*reverse line feed (ri) '_'*/                     0,
	/*single-shift two (ss2) '_'*/                     0,
	/*single-shift three (ss3) '_'*/                   0,
	/*device control std::string (dcs) '_'*/                0,
	/*private use one (pu1) '''*/                      0,
	/*private use two (pu2) '''*/                      0,
	/*std::set transmit state (sts) '"'*/                   0,
	/*cancel character (cch) '"'*/                     0,
	/*message waiting (mw) ''*/                       0,
	/*start of guarded area (spa) '-'*/                0,
	/*end of guarded area (epa) '-'*/                  0,
	/*start of std::string (sos) '_'*/                      0,
	/*single graphic character introducer (sgci) 'T'*/ 0,
	/*single character introducer (sci) '_'*/          0,
	/*control sequence introducer (csi) '>'*/          0,
	/*std::string terminator (st) '_'*/                     0,
	/*operating system command (osc) '_'*/             0,
	/*privacy message (pm) '_'*/                       0,
	/*application program command (apc) '_'*/          0,
	/*no-break space ' '*/                             0,
	/*inverted exclamation mark 'Ў'*/                  0,
	/*cent sign 'ў'*/                                  0,
	/*pound sign '_'*/                                 0,
	/*currency sign '¤'*/                              0,
	/*yen sign '_'*/                                   0,
	/*broken bar '¦'*/                                 0,
	/*section sign '§'*/                               0,
	/*diaeresis 'Ё'*/                                  RusUpper | RussianVowel,
	/*copyright sign 'c'*/                             0,
	/*feminine ordinal indicator 'Є'*/                 0,
	/*left pointing double angle quotation mark '<'*/  0,
	/*not sign '¬'*/                                   0,
	/*soft hyphen '-'*/                                0,
	/*registered sign 'R'*/                            0,
	/*macron 'Ї'*/                                     0,
	/*degree sign '°'*/                                0,
	/*plus-minus sign '+'*/                            0,
	/*superscript two '_'*/                            0,
	/*superscript three '_'*/                          0,
	/*acute '_'*/                                      0,
	/*micro sign 'ч'*/                                 GerLower | GerUpper,
	/*pilcrow sign '¶'*/                               0,
	/*middle dot '·'*/                                 0,
	/*cedilla 'ё'*/                                    RusLower | RussianVowel,
	/*superscript one '№'*/                            0,
	/*masculine ordinal indicator 'є'*/                0,
	/*right pointing double angle quotation mark '>'*/ 0,
	/*vulgar fraction one quarter '_'*/                0,
	/*vulgar fraction one half '_'*/                   0,
	/*vulgar fraction three quarters '_'*/             0,
	/*inverted question mark 'ї'*/                     0,
	/*latin capital letter a with grave 'А'*/          RusUpper | RussianVowel,
	/*latin capital letter a with acute 'Б'*/          RusUpper,
	/*latin capital letter a with circumflex 'В'*/     RusUpper | GerUpper | EngUpper | LatinVowel,
	/*latin capital letter a with tilde 'Г'*/          RusUpper,
	/*latin capital letter a with diaeresis 'Д'*/      RusUpper | GerUpper | LatinVowel,
	/*latin capital letter a with ring above 'Е'*/     RusUpper | RussianVowel,
	/*latin capital ligature ae 'Ж'*/                  RusUpper,
	/*latin capital letter c with cedilla 'З'*/        RusUpper | GerUpper | EngUpper,
	/*latin capital letter e with grave 'И'*/          RusUpper | GerUpper | EngUpper | LatinVowel | RussianVowel,
	/*latin capital letter e with acute 'Й'*/          RusUpper | GerUpper | EngUpper | LatinVowel,
	/*latin capital letter e with circumflex 'К'*/     RusUpper | GerUpper | EngUpper | LatinVowel,
	/*latin capital letter e with diaeresis 'Л'*/      RusUpper,
	/*latin capital letter i with grave 'М'*/          RusUpper,
	/*latin capital letter i with acute 'Н'*/          RusUpper,
	/*latin capital letter i with circumflex 'О'*/     RusUpper | RussianVowel,
	/*latin capital letter i with diaeresis 'П'*/      RusUpper,
	/*latin capital letter eth (icelandic) 'Р'*/       RusUpper,
	/*latin capital letter n with tilde 'С'*/          RusUpper | GerUpper | EngUpper,
	/*latin capital letter o with grave 'Т'*/          RusUpper,
	/*latin capital letter o with acute 'У'*/          RusUpper | RussianVowel,
	/*latin capital letter o with circumflex 'Ф'*/     RusUpper | GerUpper | EngUpper | LatinVowel,
	/*latin capital letter o with tilde 'Х'*/          RusUpper,
	/*latin capital letter o with diaeresis 'Ц'*/      RusUpper | GerUpper | EngUpper | LatinVowel,
	/*multiplication sign 'Ч'*/                        RusUpper,
	/*latin capital letter o with stroke 'Ш'*/         RusUpper,
	/*latin capital letter u with grave 'Щ'*/          RusUpper,
	/*latin capital letter u with acute 'Ъ'*/          RusUpper,
	/*latin capital letter u with circumflex 'Ы'*/     RusUpper | GerUpper | EngUpper | LatinVowel | RussianVowel,
	/*latin capital letter u with diaeresis 'Ь'*/      RusUpper | GerUpper | LatinVowel,
	/*latin capital letter y with acute 'Э'*/          RusUpper | RussianVowel,
	/*latin capital letter thorn (icelandic) 'Ю'*/     RusUpper | RussianVowel,
	/*latin small letter sharp s (german) 'Я'*/        RusUpper | GerLower | GerUpper | RussianVowel,
	/*latin small letter a with grave 'а'*/            RusLower | RussianVowel,
	/*latin small letter a with acute 'б'*/            RusLower,
	/*latin small letter a with circumflex 'в'*/       RusLower | GerLower | EngLower | LatinVowel,
	/*latin small letter a with tilde 'г'*/            RusLower,
	/*latin small letter a with diaeresis 'д'*/        RusLower | GerLower | LatinVowel,
	/*latin small letter a with ring above 'е'*/       RusLower | RussianVowel,
	/*latin small ligature ae 'ж'*/                    RusLower,
	/*latin small letter c with cedilla 'з'*/          RusLower | GerLower | EngLower,
	/*latin small letter e with grave 'и'*/            RusLower | GerLower | EngLower | LatinVowel | RussianVowel,
	/*latin small letter e with acute 'й'*/            RusLower | GerLower | EngLower | LatinVowel,
	/*latin small letter e with circumflex 'к'*/       RusLower | GerLower | EngLower | LatinVowel,
	/*latin small letter e with diaeresis 'л'*/        RusLower,
	/*latin small letter i with grave 'м'*/            RusLower,
	/*latin small letter i with acute 'н'*/            RusLower,
	/*latin small letter i with circumflex 'о'*/       RusLower | RussianVowel,
	/*latin small letter i with diaeresis 'п'*/        RusLower,
	/*latin small letter eth (icelandic) 'р'*/         RusLower,
	/*latin small letter n with tilde 'с'*/            RusLower | GerLower | EngLower,
	/*latin small letter o with grave 'т'*/            RusLower,
	/*latin small letter o with acute 'у'*/            RusLower | RussianVowel,
	/*latin small letter o with circumflex 'ф'*/       RusLower | GerLower | EngLower | LatinVowel,
	/*latin small letter o with tilde 'х'*/            RusLower,
	/*latin small letter o with diaeresis 'ц'*/        RusLower | GerLower | EngLower | LatinVowel,
	/*division sign 'ч'*/                              RusLower,
	/*latin small letter o with stroke 'ш'*/           RusLower,
	/*latin small letter u with grave 'щ'*/            RusLower,
	/*latin small letter u with acute 'ъ'*/            RusLower,
	/*latin small letter u with circumflex 'ы'*/       RusLower | GerLower | EngLower | LatinVowel | RussianVowel,
	/*latin small letter u with diaeresis 'ь'*/        RusLower | GerLower | LatinVowel,
	/*latin small letter y with acute 'э'*/            RusLower | RussianVowel,
	/*latin small letter thorn (icelandic) 'ю'*/       RusLower | RussianVowel,
	/*latin small letter y with diaeresis  'я'*/       RusLower | RussianVowel
};








//  =============  Punctuation Letters ======================

//====================================================
//============= ENGLISH                   ============
//====================================================


static bool is_generic_upper(BYTE x)
{
	// why ,,
	return		(ASCII[x] & EngUpper) > 0;
};

static bool is_generic_lower(BYTE x)
{
	return		(ASCII[x] & EngLower) > 0 || x >= 128;
};

static bool is_generic_alpha(BYTE x)
{
	return is_english_alpha(x) || x >= 128;
};

static bool is_URL_alpha(BYTE x)
{
	return (ASCII[x] & URL_CHAR) > 0;
};


bool is_english_upper(BYTE x)
{
	return		(ASCII[x] & EngUpper) > 0;
};

static bool is_english_upper_vowel(BYTE x)
{
	return			((ASCII[x] & EngUpper) > 0)
		&& ((ASCII[x] & LatinVowel) > 0);
};


static bool is_english_lower(BYTE x)
{
	return		(ASCII[x] & EngLower) > 0;
};


bool is_english_alpha(BYTE x)
{
	return is_english_lower(x) || is_english_upper(x);
};

static BYTE etoupper(BYTE ch)
{
	if (ch >= (BYTE)'a' && ch <= (BYTE)'z')
		return ch -= 'a' - 'A';
	else
		switch (ch) {
		case ccedille: return Ccedille; // C with cedille
		case egrave: return Egravis;  // E with gravis
		case ezirkun: return Ezirkun;  // E with zirkun
		case azirkun: return Azirkun;  // A with zirkun
		case ozirkun: return Ozirkun;  // O with zirkun
		case ouml: return Ouml;  // O umlaut
		case ntilda: return Ntilda;  // N with tilda
		case uzirkun: return Uzirkun;  // U with zirkun
		case eacute: return Eakut;  // E acut
		default: return ch;
		};
};


static BYTE etolower(BYTE ch)
{
	if (ch >= (BYTE)'A' && ch <= (BYTE)'Z')
		return ch += 'a' - 'A';
	else
		switch (ch) {
		case Ccedille: return ccedille; // C with cedille
		case Egravis: return egrave;  // E with gravis
		case Ezirkun: return ezirkun;  // E with zirkun
		case Azirkun: return azirkun;  // A with zirkun
		case Ozirkun: return ozirkun;  // O with zirkun
		case Ouml: return ouml;  // O umlaut
		case Ntilda: return ntilda;  // N with tilda
		case Uzirkun: return uzirkun;  // U with zirkun
		case Eakut: return eacute;  // E acut
		default: return ch;
		};
};


//====================================================
//============= GERMAN                  ============
//====================================================

static bool is_german_upper(BYTE x)
{
	return		(ASCII[x] & GerUpper) > 0;
};

static bool is_german_lower(BYTE x)
{
	return		(ASCII[x] & GerLower) > 0;
};


static bool is_german_upper_vowel(BYTE x)
{
	return			(ASCII[x] & GerUpper)
		&& (ASCII[x] & LatinVowel);

};

static bool is_german_alpha(BYTE x)
{
	return is_german_lower(x) || is_german_upper(x);
};

static BYTE gtoupper(BYTE ch)
{
	if (is_english_lower(ch))
		return etoupper(ch);
	else
		switch (ch)
		{
		case auml: return Auml;;
		case uuml: return Uuml;
		case ouml: return Ouml;
		default: return ch;
		};
};

static BYTE gtolower(BYTE ch)
{
	if (is_english_upper(ch))
		return etolower(ch);
	else
		switch (ch)
		{
		case Auml: return auml;;
		case Uuml: return uuml;
		case Ouml: return ouml;
		default: return ch;
		};
};

//====================================================
//============= RUSSIAN                  ============
//====================================================

static bool is_russian_upper(BYTE x)
{
	return		(ASCII[x] & RusUpper) > 0;
};

static bool is_russian_lower(BYTE x)
{
	return		(ASCII[x] & RusLower) > 0;
};

static bool is_russian_upper_vowel(BYTE x)
{
	return			((ASCII[x] & RusUpper) > 0)
		&& ((ASCII[x] & RussianVowel) > 0);
};



static bool is_russian_alpha(BYTE x)
{
	return is_russian_lower(x) || is_russian_upper(x);
};

static BYTE rtoupper(BYTE ch)
{
	if (ch == LowerJO) return UpperJO;
	if (ch == '\'') return '\'';

	if (is_russian_lower(ch))
		return  ch - (RussianLowerA - RussianUpperA);
	else
		return ch;
};

static BYTE rtolower(BYTE ch)
{
	if (ch == UpperJO) return LowerJO;
	if (ch == '\'') return '\'';

	if (is_russian_upper(ch))
		return ch + RussianLowerA - RussianUpperA;
	else
		return ch;
};


// ================== IsSuperEqualChar проверяет, что символы равны с точностью до регистра
//  и с точностью до "языка", m.е. латинское "a" будет равно  русскому "а".



//========================================= ===========
//============= General encoding functions ============
//====================================================

static bool is_upper_vowel(BYTE x, MorphLanguageEnum Langua)
{
	switch (Langua)
	{
	case morphFioDisclosures:
	case morphRussian: return is_russian_upper_vowel(x);
	case morphEnglish: return is_english_upper_vowel(x);
	case morphGerman: return is_german_upper_vowel(x);
	default: break;   // other languages: assert below
	};
	assert(false);
	return false;
};

bool is_upper_consonant(BYTE x, MorphLanguageEnum Langua)
{
	if (!is_upper_alpha(x, Langua)) return false;
	return !is_upper_vowel(x, Langua);
};

bool is_alpha(BYTE x)
{
	return is_russian_alpha(x) || is_german_alpha(x);
};



bool is_lower_alpha(BYTE x, MorphLanguageEnum Langua)
{
	switch (Langua)
	{
	case morphFioDisclosures:
	case morphRussian: return is_russian_lower(x);
	case morphEnglish: return is_english_lower(x);
	case morphGerman: return is_german_lower(x);
	case morphGeneric: return is_generic_lower(x);
	case morphURL: return false;
	default: break;   // other languages: assert below
	};
	assert(false);
	return false;
};

bool is_upper_alpha(BYTE x, MorphLanguageEnum Langua)
{
	switch (Langua)
	{
	case morphFioDisclosures:
	case morphRussian: return is_russian_upper(x);
	case morphEnglish: return is_english_upper(x);
	case morphGerman: return is_german_upper(x);
	case morphGeneric: return is_generic_upper(x);
	case morphURL: return false;
	default: break;   // other languages: assert below
	};
	assert(false);
	return false;
};




BYTE ReverseChar(BYTE ch, MorphLanguageEnum langua)
{
	if (langua == morphGerman)
	{
		if (is_english_lower(ch))
			return etoupper(ch);
		else
			if (is_english_upper(ch))
				return etolower(ch);
			else switch (ch)
			{
			case Auml: return auml;
			case auml: return Auml;;
			case Uuml: return uuml;
			case uuml: return Uuml;
			case Ouml: return ouml;
			case ouml: return Ouml;
			default: return ch;
			};
	}
	else if (langua == morphGeneric)
	{
		if (is_english_lower(ch))
			return etoupper(ch);
		else
			if (is_english_upper(ch))
				return etolower(ch);

	}
	else
		if (is_russian_lower(ch))
			return rtoupper(ch);
		else
			if (is_russian_upper(ch))
				return rtolower(ch);
			else
				if (is_english_lower(ch))
					return etoupper(ch);
				else
					if (is_english_upper(ch))
						return etolower(ch);

	return ch;
};






// конвертирует из прописные  кириллицы в строчную


// конвертирует из прописные  кириллицы в строчную

template <class T, class Pred, class Conv>
T& RegisterConverter(T& word, size_t Len, Pred P, Conv C)
{
	for (size_t i = 0; i < Len; i++)
		if (P((BYTE)word[i]))
			word[i] = C((BYTE)word[i]);

	return word;
}


template <class T>
T& GerEngRusMakeUpperTemplate(T& word, MorphLanguageEnum Langua, size_t Len)
{
	if (Len == 0) return word;

	if (Langua == morphGerman)
		return RegisterConverter(word, Len, is_german_lower, gtoupper);
	else
		for (size_t i = 0; i < Len; i++)
			if (is_russian_lower((BYTE)word[i]))
				word[i] = rtoupper((BYTE)word[i]);
			else
				if (is_english_lower((BYTE)word[i]))
					word[i] = etoupper((BYTE)word[i]);

	return word;
};


std::string& RmlMakeUpper(std::string& word, MorphLanguageEnum langua)
{
	GerEngRusMakeUpperTemplate(word, langua, word.length());
	return word;
};

std::string& RmlMakeLower(std::string& word, MorphLanguageEnum langua)
{
	if (langua == morphGerman)
		return RegisterConverter(word, word.length(), is_german_upper, gtolower);
	for (size_t i = 0; i < word.length(); i++)
		if (is_russian_upper((BYTE)word[i]))
			word[i] = rtolower((BYTE)word[i]);
		else if (is_english_upper((BYTE)word[i]))
			word[i] = etolower((BYTE)word[i]);
	return word;
};

std::string& EngMakeUpper(std::string& word)
{
	return RegisterConverter(word, word.length(), is_english_lower, etoupper);
}

std::string& EngMakeLower(std::string& word)
{
	return RegisterConverter(word, word.length(), is_english_upper, etolower);
}

bool is_alpha(BYTE x, MorphLanguageEnum langua)
{
	switch (langua)
	{
	case morphFioDisclosures:
	case morphRussian: return is_russian_alpha(x);
	case morphEnglish: return is_english_alpha(x);
	case morphGerman: return is_german_alpha(x);
	case morphGeneric: return is_generic_alpha(x);
	case morphURL: return is_URL_alpha(x);
	default: break;
	};
	assert(false);
	return false;
};

static bool is_arab_digit(BYTE c)
{
	return c >= '0' && c <= '9';
}

bool CheckLanguageSingleByte(const char* word, MorphLanguageEnum langua)
{
	bool (*SymbolChecker)(BYTE) = 0;
	switch (langua) {
	case morphRussian: SymbolChecker = is_russian_alpha; break;
	case morphGerman: SymbolChecker = is_german_alpha; break;
	case morphEnglish: SymbolChecker = is_english_alpha; break;
	case morphDigits: SymbolChecker = is_arab_digit; break;
	default: break;
	};
	if (!SymbolChecker) return false;
	for (const char* p = word; *p; p++)
		if (!SymbolChecker((BYTE)*p) && (BYTE)*p != '-')
			return false;
	return true;
}

bool IsMorphAlphabetWord(const std::string& utf8, MorphLanguageEnum langua)
{
	std::string s8;
	return convert_from_utf8_strict(utf8, langua, s8) && CheckLanguageSingleByte(s8.c_str(), langua);
}

bool IsMorphAlphabetCapital(const std::string& utf8, MorphLanguageEnum langua)
{
	std::string s8;
	return convert_from_utf8_strict(utf8, langua, s8) && !s8.empty() && is_upper_alpha((BYTE)s8[0], langua);
}

bool IsRussian(const char* word)
{
	return CheckLanguageSingleByte(word, morphRussian);
}


template<class T>
void ConvertJO2JeTemplate(T& src, size_t Length)
{
	for (size_t i = 0; i < Length; i++)
	{
		if (((BYTE)src[i]) == LowerJO)
			src[i] = RussianLowerE;
		else
			if (((BYTE)src[i]) == UpperJO)
				src[i] = RussianUpperE;
	}

};

void ConvertJO2Je(char* src, size_t Length)
{
	ConvertJO2JeTemplate(src, Length);
};


void ConvertJO2Je(std::string& src)
{

	ConvertJO2JeTemplate(src, src.length());
};

std::string convert_from_utf8(const char* utf8str, const MorphLanguageEnum langua) {
	// morphGeneric/morphURL texts (DDC) are processed as raw utf8 bytes
	if (langua == morphGeneric || langua == morphURL) {
		return utf8str;
	}
	if (langua == morphRussian || langua == morphFioDisclosures) {
		return convert_utf8_to_cp1251(utf8str);
	}
	return convert_utf8_to_cp1252(utf8str);
}


bool convert_from_utf8_strict(const std::string& utf8, const MorphLanguageEnum langua, std::string& single_byte) {
	if (is_raw_utf8_language(langua)) {
		single_byte = utf8;
		return true;
	}
	if (langua == morphRussian || langua == morphFioDisclosures) {
		return convert_utf8_to_cp1251_strict(utf8.c_str(), single_byte);
	}
	return convert_utf8_to_cp1252_strict(utf8.c_str(), single_byte);
}

std::string convert_to_utf8(const std::string& str, const MorphLanguageEnum langua) {
	if (langua == morphGeneric || langua == morphURL) {
		return str;
	}
	if (langua == morphRussian || langua == morphFioDisclosures) {
		return convert_cp1251_to_utf8(str);
	}
	return convert_cp1252_to_utf8(str);
}




#include "nlp_base/common/utilit.h"
#include <locale>
#include <cwctype>
#include <codecvt>
#include <zlib.h>
#define DOCTEST_CONFIG_IMPLEMENT
#include "nlp_base/contrib/doctest/doctest.h"

TEST_CASE("unicode1")
{
    std::string eng = "-/QWERTYUIOPASDFGHJKLZXCVBNMMMqwertyuioopasdfghjklzxcvbnm";
    CHECK(IsEnglishWord(eng));

    CHECK(IsGermanWord("Ä"));
    CHECK(!IsRussianWord("Ä"));
    CHECK(!IsEnglishWord("Ä"));

    std::string ger = "ÄÖÜßäöü" + eng;
    CHECK(IsGermanWord(ger));

    std::string rus = "-/йцукенгшщзхъёфывапролджэячсмитьбююЙЦУКЕНГШЩЗХЪЁФЫВАПРОЛДЖЭЯЧСМИТЬБЮЮ";
    CHECK(IsRussianWord(rus));
    std::string lower_rus = "йцукенгшщзхъёфывапролджэячсмитьбюю";
    std::string upper_rus = "ЙЦУКЕНГШЩЗХЪЁФЫВАПРОЛДЖЭЯЧСМИТЬБЮЮ";
    ;
    std::string a1 = lower_rus;
    CHECK(upper_rus == MakeUpper(a1));

    a1 = upper_rus;
    CHECK(lower_rus == MakeLower(upper_rus));

    std::string ger_lower = "äöüß";
    std::string ger_upper = "ÄÖÜß";

    a1 = ger_lower;
    a1 = MakeUpper(a1);
    CHECK(ger_upper == a1);

    a1 = ger_upper;
    CHECK(ger_lower == MakeLower(a1));
}

TEST_CASE("unicode2")
{
    CHECK(ContainsRussianLetter("zzzЯzzz"));
    CHECK(U'a' == GetFirstChar("abc"));
    CHECK(U'ю' == GetFirstChar("юля"));
    CHECK(U'ẞ' == GetFirstChar("ẞ")); // 3 bytes
    CHECK(IsUpperRussianVowel(U'Ю'));
    CHECK(CountLettersInUtf8(std::string("юẞ")) == 2);
    CHECK(FirstLetterIsUpper(std::string("мама")) == false);
    CHECK(FirstLetterIsUpper(std::string("Мама")) == true);
    CHECK(FirstLetterIsUpper(std::string("Mother")) == true);
    CHECK(FirstLetterIsUpper(std::string("mother")) == false);
    CHECK(FirstLetterIsUpper(std::string("122")) == false);
    CHECK(FirstLetterIsUpper(std::string("!@")) == false);
}
TEST_CASE("unicode_title")
{
    std::string s = "john";
    MakeTitle(s);
    CHECK("John" == s);

    s = "МАМА";
    MakeTitle(s);
    CHECK("Мама" == s);
}

TEST_CASE("check_english")
{
    // possibly unused
    const std::locale c_locale("C");
    CHECK(std::isalpha('a', c_locale));
    CHECK(std::isalpha('z', c_locale));
    CHECK(std::isalpha('A', c_locale));
    CHECK(!std::isalpha('1', c_locale));
}

TEST_CASE("check_utf16")
{
    std::string rus_utf8 = "zмама";
    CHECK(9 == rus_utf8.length());
    std::wstring wstr = utf8_to_wstring(rus_utf8);
    CHECK(5 == wstr.length());
    std::string s = wstring_to_utf8(wstr);
    CHECK(s == rus_utf8);
}

TEST_CASE("wstring_outside_bmp")
{
    std::string s = "a\xF0\x9F\x98\x80"
                    "b"; // a😀b
    std::wstring w = utf8_to_wstring(s);
    if (sizeof(wchar_t) == 4)
    {
        CHECK(w.length() == 3);
        CHECK((uint32_t)w[1] == 0x1F600);
    }
    CHECK(wstring_to_utf8(w) == s);
}

TEST_CASE("check_punct")
{
    std::string puncts = "!\"#$%&'()*+,-./:;<=>?@[]^_`{|}";
    for (auto i : puncts)
    {
        CHECK(std::iswpunct(i) != 0);
    }
    CHECK(std::iswpunct(U'Я') == 0);
}

TEST_CASE("check_gzip")
{
    auto path = fs::path(__FILE__).parent_path() / "a.txt.gz";
    gzFile file = gzopen(path.c_str(), "rb");
    REQUIRE(file);

    char buffer[1024];
    int cnt = 0;
    while (gzgets(file, buffer, sizeof(buffer)) != nullptr)
    {
        ++cnt;
    }
    gzclose(file);
    CHECK(3 == cnt);
}

int main(int argc, char** argv)
{
    init_plog(plog::Severity::debug, "test_common.log");
    doctest::Context context;
    context.applyCommandLine(argc, argv);
    int res;
    try
    {
        res = context.run(); // run doctest
    }
    catch (std::exception& e)
    {
        PLOGE << e.what();
        return 1;
    }
    // important - query flags (and --exit) rely on the user doing this
    if (context.shouldExit())
    {
        return res;
    }
    return res;
}

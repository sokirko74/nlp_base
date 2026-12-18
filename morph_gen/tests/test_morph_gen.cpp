#include "nlp_base/common/utilit.h"
#include "nlp_base/lemmatizer_base_lib/MorphanHolder.h"
#include "nlp_base/lemmatizer_base_lib/MorphDictBuilder.h"
#include "nlp_base/lemmatizer_base_lib/Paradigm.h"
#include "nlp_base/morph_wizard/flexia_model.h"
#include "nlp_base/lemmatizer_base_lib/Lemmatizers.h"

#define DOCTEST_CONFIG_IMPLEMENT
#include "nlp_base/contrib/doctest/doctest.h"

TEST_CASE("form_info_serialization")
{
    CMorphForm f1("aa", "flexta", "prefix");
    auto s1 = f1.ToString();
    CMorphForm f2(s1);
    CHECK(f1 == f2);

    CMorphForm f3("aa", "", "");
    auto s3 = f3.ToString();
    CMorphForm f4(s3);
    CHECK(f3 == f4);

    CFlexiaModel m1;
    m1.m_Flexia.push_back(f1);
    m1.m_Flexia.push_back(f3);
    s1 = m1.ToString();
    CFlexiaModel m2;
    m2.FromString(s1);
    CHECK(m1 == m2);
}
std::string get_mwz_path(std::string folder)
{
    return (fs::path(__FILE__).parent_path() / folder).string();
}

// the binary dictionary of a test is built in the current folder (the build folder of ctest), not in the sources
std::string get_out_folder(std::string folder)
{
    auto out = fs::current_path() / folder;
    fs::create_directories(out);
    return out.string();
}

TEST_CASE("lemmatize_Russian_word")
{
    std::string folder = get_mwz_path("Russian1");
    std::string out = get_out_folder("Russian1");
    CMorphDictBuilder R;
    R.BuildLemmatizer(MakePath(folder, "project.mwz"), true, 5, 3, out);

    CMorphanHolder Holder;
    Holder.LoadMorphology(morphRussian, out);

    std::string word = "дума";
    std::string test = Holder.PrintMorphInfo(word, false, false, true);
    std::string canon = "+ ДУМА С нп,нс ср,жр,мр,пр,тв,вн,дт,рд,им,ед,мн\n"
                        "\t+ ДУМА С пе,нс ср,жр,мр,пр,тв,вн,дт,рд,им,ед,мн\n";
    CHECK(canon == test);

    std::vector<CFormInfo> result;
    Holder.m_pLemmatizer->CreateParadigmCollection(false, "слово", false, false, result);
    CHECK(result.size() == 1);
    auto f = result[0];
    CHECK(f.GetAncode(0) == "zz");
    auto w1 = f.GetWordForm(1);
    CHECK(w1 == "СЛОВОМ");
    CHECK(f.GetAccentedVowel(0) == 4);
    CHECK(f.GetAccentedVowel(1) == 2);
}

TEST_CASE("flatten_parts_of_a_word")
{
    std::string folder = get_mwz_path("Russian3");
    std::string out = get_out_folder("Russian3");
    CMorphDictBuilder R;
    R.BuildLemmatizer(MakePath(folder, "project.mwz"), true, -1, -1, out);

    CMorphanHolder Holder;
    Holder.LoadMorphology(morphRussian, out);

    for (std::string word : {"здание", "здания", "зданье", "зданья"})
    {
        std::vector<CFormInfo> result;
        Holder.m_pLemmatizer->CreateParadigmCollection(false, word, false, false, result);
        REQUIRE(result.size() == 1);
        CHECK(result[0].GetSrcNorm() == "ЗДАНИЕ");
        CHECK(result[0].GetCount() == 4);
        for (uint16_t i = 0; i < 4; i++)
        {
            CHECK(result[0].GetAccentedVowel(i) == 2);
        }
    }
}

void Misspell(CMorphanHolder& holder, std::string word_utf8, std::string canon)
{

    auto res = holder.CorrectMisspelledWord(word_utf8);
    if (canon == "" && res.empty())
    {
        return;
    }
    CHECK(!res.empty());
    CHECK(canon == res[0].CorrectedString);
}

TEST_CASE("misspell_Russian_word")
{
    std::string folder = get_mwz_path("Russian2");
    std::string out = get_out_folder("Russian2");
    CMorphDictBuilder R;
    R.BuildLemmatizer(MakePath(folder, "project.mwz"), true, -1, -1, out);

    CMorphanHolder holder;
    holder.LoadMorphology(morphFioDisclosures, out);

    Misspell(holder, "сакирко_а_в", "СОКИРКО_А_В");
    Misspell(holder, "сакурко_а_в", "СОКИРКО_А_В");
    Misspell(holder, "зокирко_а_в", "ЗОКИРКА_А_В");
    Misspell(holder, "сакурку_а_в", "");
}

int main(int argc, char** argv)
{
    init_plog(plog::Severity::debug, "morph_gen_test.log");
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

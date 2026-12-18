#pragma once

#include "nlp_base/common/utilit.h"
#include "nlp_base/lemmatizer_base_lib/fuzzy_result.h"
#include "nlp_base/lemmatizer_base_lib/Lemmatizers.h"
#include "nlp_base/agramtab/agramtab.h"

// input and output strings are in utf8
class CMorphanHolder
{
    DwordVector _GetLemmaIds(bool bNorm, std::string& word_str, bool capital, bool bUsePrediction) const;
    // word_s8 is in the single-byte encoding of the dictionary
    static void _GetParadigmCollection(const CLemmatizer* lemmatizer, std::string word_s8,
                                       std::vector<CFormInfo>& paradigms);

protected:
    std::string GetGrammems(const char* tab_str) const;

public:
    bool m_bLoaded;
    MorphLanguageEnum m_CurrentLanguage;
    CAgramtab* m_pGramTab;
    CLemmatizer* m_pLemmatizer;

    CMorphanHolder();
    ~CMorphanHolder();

    void LoadMorphology(MorphLanguageEnum langua, std::string custom_folder = "");
    void LoadOnlyLemmatizer(MorphLanguageEnum langua, std::string custom_folder = "");
    void LoadOnlyGramtab(MorphLanguageEnum langua, std::string custom_folder = "");

    void DeleteProcessors();
    DwordVector GetLemmaIds(std::string lemma, bool is_capital) const;
    DwordVector GetLemmaIds(std::string str) const;
    DwordVector GetWordFormIds(std::string word_form) const;
    // the paradigms of a utf-8 word; false if the word has a character that is not in the code page of the
    // morphology or the lemmatizer fails
    bool CreateParadigmCollection(bool bNorm, const std::string& word_utf8, bool capital, bool bUsePrediction,
                                  std::vector<CFormInfo>& paradigms) const;
    std::string id_to_string(long id) const;
    std::string PrintMorphInfo(std::string Form, bool printIds, bool printForms, bool sortParadigms) const;
    std::string LemmatizeJson(std::string word_utf8, bool withParadigms, bool prettyJson = false,
                              bool sortForms = false) const;
    bool IsInDictionary(std::string WordForm) const;
    std::vector<CFuzzyResult> CorrectMisspelledWord(std::string word_utf8) const;
};

extern const CMorphanHolder& GetMHolder(MorphLanguageEnum l);
const CMorphanHolder& GlobalLoadMorphHolder(MorphLanguageEnum l, bool only_gramtab = false,
                                            std::string custom_directory = "");

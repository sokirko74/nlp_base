// ==========  This file is under  LGPL, the GNU Lesser General Public License
// ==========  Dialing Lemmatizer (www.aot.ru)
// ==========  Copyright by Alexey Sokirko, Andrey Putrin

#pragma once

#pragma warning(disable : 4786)

#include "MorphDict.h"
#include "Paradigm.h"
#include "Statistic.h"
#include "Predict.h"
#include "common_consts.h"

#pragma warning(disable : 4250)

typedef enum
{
    subjFinance = 1,
    subjComputer = 2,
    subjLiterature = 4
} SubjectEnum;

class CAgramtab;

class CLemmatizer : public CMorphDict
{
    bool m_bEnablePrediction;
    void predict_hyphen_word(std::string& wordform, bool capital, std::vector<CFormInfo>& Result) const;

    bool LemmatizeWord(std::string& InputWordStr, const bool cap, const bool predict,
                       std::vector<CAutomAnnotationInner>& results, bool bGetLemmaInfos) const;
    void PredictByDataBase(std::string InputWordStr, std::vector<CAutomAnnotationInner>& results, bool is_cap) const;
    bool IsProperNamePrediction(const CAgramtab* gramtab, uint32_t LemmaInfoNo, uint16_t ItemNo) const;

protected:
    // Postfixes-particles, that do not change the meaning
    std::set<std::string> m_HyphenPostfixes;
    // productive prefixes
    std::set<std::string> m_HyphenPrefixes;

    CStatistic m_Statistic;
    CPredictBase m_Predict;
    std::set<std::string> m_PrefixesSet;

    virtual void FilterSrc(std::string& src) const {};

    void ReadOptions(std::string FileName);

    // prediction by suffix
    bool CheckAbbreviation(std::string InputWordStr, std::vector<CAutomAnnotationInner>& FindResults,
                           bool is_cap) const;
    CAutomAnnotationInner ConvertPredictTupleToAnnot(const CPredictTuple& input) const;
    bool IsPrefix(const std::string& Prefix) const;

    // the single-byte encoding of the dictionary (cp1251/cp1252), used only inside the lemmatizer
    friend class CMorphanHolder;
    static void CreateDecartProduction(const std::vector<CFormInfo>& results1, const std::vector<CFormInfo>& results2,
                                       std::vector<CFormInfo>& results);
    bool PredictProperNameS8(const CAgramtab* gramtab, std::string word, std::vector<CFormInfo>& result) const;
    bool CheckABCS8(const std::string& WordForm) const;
    bool IsHyphenPostfix(const std::string& Postfix) const;
    bool IsHyphenPrefix(const std::string& Prefix) const;
    // bSort sorts the homonyms (see CFormInfo::operator<), otherwise their order depends on the numbers of flexia models
    bool CreateParadigmCollectionS8(bool bNorm, std::string& WordStr, bool capital, bool bUsePrediction,
                                    std::vector<CFormInfo>& Result, bool bSort = true) const;
    bool GetAllAncodesAndLemmasQuickS8(std::string& InputWordStr, bool capital, char* OutBuffer, size_t MaxBufferSize,
                                       bool bUsePrediction) const;
    bool IsInDictionaryS8(std::string& word, const bool cap) const;
    std::vector<CFuzzyResult> CorrectMisspelledWordS8(std::string InputWordStr, size_t maxStrDistance = 2) const;

public:
    bool m_bLoaded;
    bool m_bMaximalPrediction;
    bool m_bAllowRussianJo;

    CLemmatizer(MorphLanguageEnum Language);
    virtual ~CLemmatizer();

    MorphLanguageEnum GetLanguage() const { return m_pFormAutomat->m_Language; };
    const CStatistic& GetStatistic() const;
    void LoadDictionariesFromPath(std::string load_path);
    void LoadDictionariesRegistry();
    bool LoadStatisticRegistry(SubjectEnum subj);
    // The interface is in utf-8. A word with a character outside the code page of the dictionary (cp1251 for
    // Russian, cp1252 for German and English) is not found (false).
    // bSort sorts the homonyms (see CFormInfo::operator<), otherwise their order depends on the numbers of flexia models;
    // capital is the case of the first letter in the alphabet of the morphology (a Latin capital letter is not capital
    // for Russian)
    bool CreateParadigmCollection(bool bNorm, const std::string& word_utf8, bool bUsePrediction,
                                  std::vector<CFormInfo>& Result, bool bSort = true) const;
    // the same with the given case of the word
    bool CreateParadigmCollection(bool bNorm, const std::string& word_utf8, bool capital, bool bUsePrediction,
                                  std::vector<CFormInfo>& Result, bool bSort = true) const;
    // the lemmas and the ancodes of a word: "lemma ancodes#lemma ancodes#..."
    bool GetAllAncodesAndLemmasQuick(const std::string& word_utf8, bool capital, std::string& result,
                                     bool bUsePrediction) const;
    bool CreateParadigmFromID(uint32_t id, CFormInfo& Result) const;
    bool IsInDictionary(const std::string& word_utf8, const bool cap) const;
    // the word consists of the letters of the dictionary
    bool CheckABC(const std::string& word_utf8) const;
    // the prediction of an unknown word as a personal name or a surname: the most frequent one of the prediction
    // base with the same suffix (`Дамблдор`, `Дюваль`); Mapost (Rule_PredictProperNames) calls it in the context
    bool PredictProperName(const CAgramtab* gramtab, const std::string& word_utf8,
                           std::vector<CFormInfo>& result) const;
};

// a utf-8 word of the letters of langua in the alphabet of the morphology (or '-')
extern bool IsMorphAlphabetWord(const std::string& utf8, MorphLanguageEnum langua);
// the first character of a utf-8 word is an uppercase letter of langua in the alphabet of the morphology (a Latin
// capital letter is not capital for Russian), as the lemmatizer takes it
extern bool IsMorphAlphabetCapital(const std::string& utf8, MorphLanguageEnum langua);

class CLemmatizerRussian : public CLemmatizer
{
public:
    CLemmatizerRussian();
    virtual ~CLemmatizerRussian() {};
    void FilterSrc(std::string& src) const;
};

class CLemmatizerEnglish : public CLemmatizer
{
public:
    CLemmatizerEnglish();
    virtual ~CLemmatizerEnglish() {};
};

class CLemmatizerGerman : public CLemmatizer
{
public:
    CLemmatizerGerman();
    virtual ~CLemmatizerGerman() {};
};

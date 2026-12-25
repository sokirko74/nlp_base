// ==========  This file is under  LGPL, the GNU Lesser General Public License
// ==========  Dialing Lemmatizer (www.aot.ru)
// ==========  Copyright by Alexey Sokirko

#pragma once

#include "../common/utilit.h"
#include "MorphAutomat.h"
#include "MorphDict.h"

class CLemmatizer;
class CAgramtab;

class CFormInfo
{
    bool m_bPrefixesWereCut;
    bool m_bFlexiaWasCut;
    std::string m_UserPrefix;
    // the second part of a compound noun with the paradigm of the first part: `республика` + `-член`
    std::string m_UserPostfix;
    CAutomAnnotationInner m_InnerAnnot;
    const CLemmaInfoAndLemma& GetLemmaInfo() const;
    const CFlexiaModel& GetFlexiaModel() const;
    bool IsValid() const;
    std::string m_InputWordBase;

    // the single-byte encoding of the dictionary (cp1251/cp1252) is used only inside the lemmatizer
    friend class CLemmatizer;
    friend class CMorphanHolder;
    std::string GetSrcNormS8() const;
    std::string GetWordFormS8(uint16_t pos) const;
    void SetUserPrefix(const std::string& UserPrefix);
    // prepends a prefix to the current one: `сине-` + `бело-` + КРАСНЫЙ
    void AddUserPrefix(const std::string& UserPrefix);
    void SetUserPostfix(const std::string& UserPostfix);
    // the index of the input word form in the paradigm (0 is the lemma)
    uint16_t GetSrcItemNo() const { return m_InnerAnnot.m_ItemNo; }

public:
    const CLemmatizer* m_pParent;
    bool m_bFound;

    CFormInfo();
    void Create(const CLemmatizer* pParent, const CAutomAnnotationInner& A, const std::string& InputWordForm,
                bool bFound);
    void Copy(const CFormInfo& from);
    void AttachLemmatizer(const CLemmatizer* parent);
    bool SetParadigmId(uint32_t newVal);

    uint32_t GetParadigmId() const;
    uint32_t GetCount() const;

    std::string GetSrcNorm() const;
    std::string GetSrcAncode() const;
    BYTE GetSrcAccentedVowel() const;
    std::string GetCommonAncode() const;
    // returns the weight of this word
    int GetWordWeight() const;
    char GetLemSign() const;
    size_t GetLemmaPrefixLength() const;

    std::string GetWordForm(uint16_t pos) const;
    std::string GetAncode(uint16_t pos) const;
    BYTE GetAccentedVowel(uint16_t pos) const;

    void SetUserUnknown();
    std::string GetGramInfoStr(const CAgramtab* gramtab) const;
    // The automaton returns homonyms in the order of the numbers of flexia models, which change after the dictionary
    // packing (MorphoWizard::pack). The order of homonyms influences the results of the next stages (mapost, synan, seman),
    // so we sort them by the corpus weight (GetWordWeight, the greater go first),
    // then by the content: lemma, common gramcode, gramcode of the word form.
    bool operator<(const CFormInfo& other) const;
};

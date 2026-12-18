#pragma once

#include "../common/utilit.h"
#include "../common/rapidjson.h"

class CAgramtab;

struct CMorphForm
{
    std::string m_Gramcode;
    std::string m_FlexiaStr;
    std::string m_PrefixStr;

    CMorphForm(std::string Gramcode, std::string FlexiaStr, std::string PrefixStr);
    CMorphForm(const rapidjson::Value& j);
    CMorphForm(const std::string& s);

    bool operator==(const CMorphForm& X) const;
    void ToJson(CJsonObject& out) const;

    std::string ToString() const;
    CMorphForm& FromString(const std::string& s);
};

struct CFlexiaModel
{
    std::vector<CMorphForm> m_Flexia;
    std::string m_WiktionaryMorphTemplate;
    std::string m_Comments;

    bool operator==(const CFlexiaModel& X) const { return m_Flexia == X.m_Flexia; };
    void ToJson(CJsonObject& out) const;
    CFlexiaModel& FromJson(const rapidjson::Value& inj);

    std::string ToString() const;
    CFlexiaModel& FromString(const std::string& s);

    // adds the templates of `templates` (separated by `;`) that are not in m_WiktionaryMorphTemplate
    void MergeWiktionaryTemplates(const std::string& templates);
    const std::string& get_first_flex() const;
    const std::string& get_first_code() const;
    bool has_ancode(const std::string& search_ancode) const;

    // The order of the endings (parse_slf keeps it since 2004): the lemma first, the other endings by the line of
    // the gramcode in gramtab.json, then by the ending, the prefix and the accent (if `accents` are given: a model
    // is shared by lemmas with different accent models, so pack sorts without accents and the order of equal
    // endings stays). Returns the old index of each new position, to permute the accent models.
    std::vector<size_t> SortByGramtab(const CAgramtab* gramtab, const std::vector<BYTE>* accents = nullptr);
};

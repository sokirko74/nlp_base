// ==========  This file is under  LGPL, the GNU Lesser General Public License
// ==========  Dialing Lemmatizer (www.aot.ru)
// ==========  Copyright by Alexey Sokirko

#include "Statistic.h"
#include "nlp_base/common/bserialize.h"
#include "common_consts.h"

void CStatistic::Load(const std::string& path)
{
    ReadVector(path + WORDWEIGHT_BIN_PATH, m_WordWeights);
}

static bool less4statnode(const _statnode_t& x, const _statnode_t& y)
{
    return (x.first < y.first);
}

int CStatistic::get_WordWeight(uint32_t paradigmid) const
{

    _statnode_t findnode;
    findnode.first = paradigmid;
    std::vector<_statnode_t>::const_iterator presult =
        lower_bound(m_WordWeights.begin(), m_WordWeights.end(), findnode, less4statnode);

    if ((presult != m_WordWeights.end()) && (presult->first == findnode.first))
        return presult->second;
    return (0);
};

// ==========  This file is under  LGPL, the GNU Lesser General Public License
// ==========  Dialing Lemmatizer (www.aot.ru)
// ==========  Copyright by Alexey Sokirko, Andrey Putrin

#ifndef morph_statistics_h
#define morph_statistics_h

#include "../common/utilit.h"

typedef std::pair<int, int> _statnode_t;

class CStatistic
{
    std::vector<_statnode_t> m_WordWeights;

public:
    void Load(const std::string& path);
    int get_WordWeight(uint32_t paradigmid) const;
};

#endif

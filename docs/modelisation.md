# Modélisation 1D

La largeur et les commandes sont converties en centièmes de cm ou dixièmes de mm entiers. La longueur fixe est purement informative.
L'API rejette les dimensions ayant plus de deux décimales en cm ou une décimale en mm, afin de ne jamais tronquer une mesure saisie.

Pour chaque pièce p et longueur b, la variable booléenne y[p,b] indique son affectation. z[b] indique si la longueur b est utilisée. Chaque pièce est affectée une seule fois. La somme des largeurs dans b est au plus W × z[b]. L'objectif minimise la somme des z[b]. Les bacs sont bornés par la solution First Fit Decreasing, qui fournit une solution réalisable. En cas de limite de temps, une solution CP-SAT réalisable est conservée ; si aucune n'est trouvée, la solution FFD est retournée avec le statut « réalisable ». Seul CP-SAT avec preuve d'optimalité reçoit le statut « optimal ».

La production excédentaire est impossible car chaque pièce demandée est représentée exactement une fois. Chaque commande est suivie par son index, y compris quand plusieurs commandes ont la même largeur. Les plans identiques sont regroupés et leur répétition indiquée.

Cette formulation utilise O(n × B) variables. L'API limite à 300 pièces et 120 secondes pour protéger le serveur. Les grandes instances peuvent atteindre la limite de temps ; la solution reste réalisable mais sans preuve d'optimalité.

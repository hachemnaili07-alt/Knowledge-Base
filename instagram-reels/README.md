# Réels Instagram : astuces Tech / DevOps

5 réels verticaux prêts à publier, tirés des sujets de cette Knowledge Base.

| # | Réel | Vidéo | Couverture |
|---|------|-------|------------|
| 1 | 5 commandes Git qui vont te sauver la vie | [MP4](videos/01-git-commandes-qui-sauvent.mp4) | [PNG](covers/01-git-commandes-qui-sauvent.png) |
| 2 | Ton disque est plein à cause de Docker ? | [MP4](videos/02-docker-disque-plein.mp4) | [PNG](covers/02-docker-disque-plein.png) |
| 3 | 5 commandes kubectl que tout DevOps doit connaître | [MP4](videos/03-kubectl-indispensables.mp4) | [PNG](covers/03-kubectl-indispensables.png) |
| 4 | Serveur plein à 100 % ? Trouve le coupable | [MP4](videos/04-linux-disque-plein.mp4) | [PNG](covers/04-linux-disque-plein.png) |
| 5 | 5 astuces SSH que personne ne t'a apprises | [MP4](videos/05-ssh-astuces.mp4) | [PNG](covers/05-ssh-astuces.png) |

**Format :** 1080×1920 (9:16), 30 i/s, H.264 + AAC, environ 30 s.
Tout le contenu reste dans la zone sûre : rien d'important n'est masqué par les boutons d'Instagram.

## Structure de chaque réel

| Temps | Écran | Rôle |
|-------|-------|------|
| 0–3 s | Accroche en gros texte | Stopper le scroll |
| 3–26 s | 5 astuces : numéro, commande tapée dans un terminal, explication | La valeur |
| 26–30 s | « Tu les connaissais toutes ? » : enregistre, partage, abonne-toi | Engagement |

La bande-son incluse est un petit beat lo-fi avec des bruits de clavier synchronisés sur la frappe.
Pour plus de portée, tu peux la remplacer dans Instagram par un son tendance : baisse le son d'origine à environ 20 % pour garder les clics de clavier.

## Conseils de publication

- **Heure :** du mardi au jeudi, entre 12 h et 13 h ou entre 18 h et 20 h.
- **Rythme :** un réel par jour du lundi au vendredi, dans l'ordre (Git, Docker, Kubernetes, Linux, SSH).
- **Couverture :** choisis le PNG du dossier `covers/` comme image de couverture.
- **Commentaire épinglé :** pose une question, par exemple « Laquelle tu ne connaissais pas ? », pour lancer les réponses.
- **Story :** repartage chaque réel en story avec un sondage (« Tu connaissais ? Oui / Non »).

---

## Réel 1 : Git

**Accroche :** 5 commandes Git qui vont te sauver la vie
**Sous-titre :** La n°1 m'a déjà sauvé une semaine de travail

| # | Commande | Explication à l'écran |
|---|----------|-----------------------|
| 1 | `git reflog` | Retrouve un commit « perdu » après un reset ou un rebase raté. |
| 2 | `git commit --amend --no-edit` | Ajoute un oubli au dernier commit sans changer son message. |
| 3 | `git stash -u` | Mets tes modifs de côté, même les nouveaux fichiers, pour changer de branche. |
| 4 | `git switch -` | Reviens instantanément à la branche précédente. |
| 5 | `git bisect start` | Trouve le commit qui a cassé le code par recherche binaire. |

**Voix off (facultative) :**
> « 5 commandes Git qui vont te sauver la vie. Un : git reflog. Tu as fait un reset de trop ? Ton commit n'est pas perdu, il est là-dedans. Deux : commit amend no-edit, pour ajouter le fichier oublié au dernier commit. Trois : stash -u, qui met de côté tes modifs, même les nouveaux fichiers. Quatre : git switch tiret, pour revenir à la branche précédente. Et cinq : git bisect, qui trouve tout seul le commit qui a tout cassé. Enregistre ce réel, tu en auras besoin. »

**Légende :**

```text
Git peut te sauver la mise… si tu connais les bonnes commandes 🛟

1️⃣ git reflog : retrouve un commit "perdu"
2️⃣ git commit --amend --no-edit : corrige le dernier commit
3️⃣ git stash -u : mets tout de côté, même les nouveaux fichiers
4️⃣ git switch - : retour à la branche précédente
5️⃣ git bisect : trouve le commit qui a tout cassé

📌 Enregistre ce réel pour le jour où tu en auras besoin
💬 Laquelle tu ne connaissais pas ?

#git #github #developpeur #devops #programmation #codeur #informatique #astucedev #apprendreacoder #tech
```

---

## Réel 2 : Docker

**Accroche :** Ton disque est plein à cause de Docker ?
**Sous-titre :** 5 commandes pour récupérer des dizaines de Go

| # | Commande | Explication à l'écran |
|---|----------|-----------------------|
| 1 | `docker system df` | Vois exactement ce qui prend de la place : images, conteneurs, volumes, cache. |
| 2 | `docker container prune` | Supprime tous les conteneurs arrêtés. |
| 3 | `docker image prune -a` | Supprime les images qui ne sont utilisées par aucun conteneur. |
| 4 | `docker builder prune` | Vide le cache de build. Souvent le plus gros gain ! |
| 5 | `docker system prune -a --volumes` | ⚠️ Le grand ménage. Les volumes inutilisés partent aussi : vérifie avant. |

**Voix off (facultative) :**
> « Ton disque est plein ? Docker est sûrement coupable. D'abord, docker system df pour voir ce qui prend de la place. Ensuite, container prune pour virer les conteneurs arrêtés. Image prune tiret a pour les images inutilisées. Builder prune pour vider le cache de build, c'est souvent là que se cachent des dizaines de gigas. Et si tu veux tout nettoyer : system prune avec volumes. Mais attention, tes volumes inutilisés partent aussi. »

**Légende :**

```text
Docker mange ton disque en silence 🐳💾

1️⃣ docker system df : le diagnostic
2️⃣ docker container prune : conteneurs arrêtés
3️⃣ docker image prune -a : images inutilisées
4️⃣ docker builder prune : le cache de build (souvent le jackpot)
5️⃣ docker system prune -a --volumes : le grand ménage ⚠️

⚠️ La 5 supprime aussi les volumes non utilisés : vérifie avant de lancer !

📌 Enregistre pour ton prochain "No space left on device"

#docker #devops #conteneurs #linux #sysadmin #cloud #developpeur #informatique #astucedev #tech
```

---

## Réel 3 : Kubernetes

**Accroche :** 5 commandes kubectl que tout DevOps doit connaître
**Sous-titre :** Celles que j'utilise tous les jours en prod

| # | Commande | Explication à l'écran |
|---|----------|-----------------------|
| 1 | `kubectl get pods -A` | Liste les pods de tous les namespaces d'un coup. |
| 2 | `kubectl describe pod <pod>` | Lis les Events en bas : c'est là qu'on voit pourquoi un pod ne démarre pas. |
| 3 | `kubectl logs <pod> --previous` | Les logs du conteneur AVANT son crash. Indispensable en CrashLoopBackOff. |
| 4 | `kubectl exec -it <pod> -- sh` | Ouvre un shell directement dans le conteneur. |
| 5 | `kubectl port-forward svc/api 8080:80` | Accède à un service du cluster depuis ta machine, sans l'exposer. |

**Voix off (facultative) :**
> « 5 commandes kubectl que j'utilise tous les jours. Get pods tiret A, pour voir tous les pods de tous les namespaces. Describe pod : descends tout en bas, les Events te disent pourquoi ça ne démarre pas. Logs previous : les logs d'avant le crash, indispensable en CrashLoopBackOff. Exec tiret it pour ouvrir un shell dans le conteneur. Et port-forward pour accéder à un service du cluster depuis ta machine. »

**Légende :**

```text
Le kit de survie kubectl ☸️

1️⃣ kubectl get pods -A : tous les pods, tous les namespaces
2️⃣ kubectl describe pod : lis les Events !
3️⃣ kubectl logs --previous : les logs d'avant le crash
4️⃣ kubectl exec -it -- sh : un shell dans le conteneur
5️⃣ kubectl port-forward : le service en local

Bonus : alias k=kubectl 😉

📌 Enregistre pour ta prochaine astreinte
💬 Ta commande kubectl préférée ?

#kubernetes #k8s #devops #cloud #sre #docker #cloudnative #informatique #developpeur #tech
```

---

## Réel 4 : Linux

**Accroche :** Serveur plein à 100 % ? Trouve le coupable
**Sous-titre :** 5 commandes Linux, dans l'ordre

| # | Commande | Explication à l'écran |
|---|----------|-----------------------|
| 1 | `df -h` | Quelle partition est pleine ? Commence toujours par là. |
| 2 | `du -sh * \| sort -h` | Les dossiers les plus lourds du répertoire courant, triés par taille. |
| 3 | `find / -xdev -size +1G` | Tous les fichiers de plus de 1 Go, sans sortir de la partition. |
| 4 | `ncdu /` | Un explorateur interactif de l'espace disque. Plus besoin de chercher à l'aveugle. |
| 5 | `lsof +L1` | ⚠️ Fichiers supprimés mais encore ouverts : l'espace n'est libéré qu'au redémarrage du process. |

**Voix off (facultative) :**
> « Serveur plein à 100 % ? Voilà la méthode. Un : df tiret h, pour trouver la partition pleine. Deux : du sort, pour classer les dossiers par taille. Trois : find avec size plus 1G, pour les fichiers géants. Quatre : ncdu, un explorateur interactif, c'est le plus rapide. Et cinq, le piège classique : tu as supprimé un gros log mais l'espace ne revient pas ? lsof plus L1 : le fichier est encore ouvert par un process. Redémarre-le. »

**Légende :**

```text
"No space left on device" 😱 La méthode en 5 étapes 🐧

1️⃣ df -h : quelle partition ?
2️⃣ du -sh * | sort -h : quels dossiers ?
3️⃣ find / -xdev -size +1G : quels fichiers géants ?
4️⃣ ncdu / : l'explorateur interactif
5️⃣ lsof +L1 : le piège des fichiers supprimés mais encore ouverts

Tu as supprimé un gros log et le disque est toujours plein ? C'est la 5 😉

📌 Enregistre pour ta prochaine alerte disque

#linux #sysadmin #devops #ubuntu #terminal #bash #serveur #informatique #opensource #tech
```

---

## Réel 5 : SSH

**Accroche :** 5 astuces SSH que personne ne t'a apprises
**Sous-titre :** La dernière est un secret bien gardé

| # | Commande | Explication à l'écran |
|---|----------|-----------------------|
| 1 | `ssh-copy-id user@serveur` | Copie ta clé publique sur le serveur. Fini les mots de passe. |
| 2 | `~/.ssh/config` : `Host prod`, `HostName 10.0.0.5`, `User admin` | Dans ~/.ssh/config : tu tapes juste « ssh prod ». |
| 3 | `ssh -J bastion user@prive` | Rebondis via un bastion en une seule commande. |
| 4 | `ssh -L 5432:localhost:5432 prod` | Un tunnel : la base de données distante devient accessible en local. |
| 5 | `[Entrée]` puis `~.` | Tue une session SSH figée sans fermer ton terminal. |

**Voix off (facultative) :**
> « 5 astuces SSH que personne ne t'a apprises. ssh-copy-id, pour te connecter par clé et oublier les mots de passe. Le fichier ssh config, pour créer des alias : tu tapes juste ssh prod. Tiret J, pour passer par un bastion en une commande. Tiret L, pour créer un tunnel vers ta base de données distante. Et le secret : ta session est figée ? Appuie sur Entrée, puis tilde point. Elle se ferme instantanément. »

**Légende :**

```text
SSH, niveau expert 🔐

1️⃣ ssh-copy-id : connexion par clé, adieu les mots de passe
2️⃣ ~/.ssh/config : des alias, "ssh prod" et c'est tout
3️⃣ ssh -J : rebond via un bastion
4️⃣ ssh -L : tunnel vers ta base distante
5️⃣ Entrée puis ~. : tue une session figée 🤯

📌 Enregistre, tu me remercieras plus tard
💬 Tu connaissais la 5 ?

#ssh #linux #devops #sysadmin #cybersecurite #terminal #cloud #informatique #developpeur #tech
```

---

## Modifier ou créer d'autres réels

Le texte de chaque réel est dans [`reels.py`](reels.py). Modifie-le, puis régénère les vidéos :

```bash
cd instagram-reels
python3 generate.py          # régénère les 5 réels
python3 generate.py 3        # régénère seulement le réel n°3
python3 generate.py --preview  # couvertures seulement, sans vidéo (rapide)
```

- Mets ton pseudo dans `HANDLE` (par exemple `"@ton_compte"`) pour qu'il apparaisse sur l'écran de fin.
- Préfixe une explication par `!` pour afficher le pictogramme d'avertissement jaune.
- Dépendances : Python 3, Pillow, numpy, ffmpeg et les polices Inter et JetBrains Mono.

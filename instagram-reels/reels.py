"""Contenu des 5 réels Instagram Tech / DevOps.

Chaque réel : une accroche, 5 astuces (commande + explication), un appel à l'action.
Modifie ce fichier puis relance `python3 generate.py` pour régénérer les vidéos.
"""

# Ton pseudo Instagram, affiché sur l'écran de fin (laisse vide pour ne rien afficher)
HANDLE = ""

REELS = [
    {
        "slug": "01-git-commandes-qui-sauvent",
        "topic": "GIT",
        "accent": (240, 80, 51),  # orange Git
        "hook": "5 commandes Git qui vont te sauver la vie",
        "hook_sub": "La n°1 m'a déjà sauvé une semaine de travail",
        "tips": [
            ("git reflog", "Retrouve un commit « perdu » après un reset ou un rebase raté."),
            ("git commit --amend --no-edit", "Ajoute un oubli au dernier commit sans changer son message."),
            ("git stash -u", "Mets tes modifs de côté, même les nouveaux fichiers, pour changer de branche."),
            ("git switch -", "Reviens instantanément à la branche précédente."),
            ("git bisect start", "Trouve le commit qui a cassé le code par recherche binaire."),
        ],
    },
    {
        "slug": "02-docker-disque-plein",
        "topic": "DOCKER",
        "accent": (0, 172, 215),  # bleu cyan Docker
        "hook": "Ton disque est plein à cause de Docker ?",
        "hook_sub": "5 commandes pour récupérer des dizaines de Go",
        "tips": [
            ("docker system df", "Vois exactement ce qui prend de la place : images, conteneurs, volumes, cache."),
            ("docker container prune", "Supprime tous les conteneurs arrêtés."),
            ("docker image prune -a", "Supprime les images qui ne sont utilisées par aucun conteneur."),
            ("docker builder prune", "Vide le cache de build. Souvent le plus gros gain !"),
            ("docker system prune -a --volumes", "!Le grand ménage. Les volumes inutilisés partent aussi : vérifie avant."),
        ],
    },
    {
        "slug": "03-kubectl-indispensables",
        "topic": "KUBERNETES",
        "accent": (66, 120, 230),  # bleu Kubernetes
        "hook": "5 commandes kubectl que tout DevOps doit connaître",
        "hook_sub": "Celles que j'utilise tous les jours en prod",
        "tips": [
            ("kubectl get pods -A", "Liste les pods de tous les namespaces d'un coup."),
            ("kubectl describe pod <pod>", "Lis les Events en bas : c'est là qu'on voit pourquoi un pod ne démarre pas."),
            ("kubectl logs <pod> --previous", "Les logs du conteneur AVANT son crash. Indispensable en CrashLoopBackOff."),
            ("kubectl exec -it <pod> -- sh", "Ouvre un shell directement dans le conteneur."),
            ("kubectl port-forward svc/api 8080:80", "Accède à un service du cluster depuis ta machine, sans l'exposer."),
        ],
    },
    {
        "slug": "04-linux-disque-plein",
        "topic": "LINUX",
        "accent": (46, 196, 120),  # vert terminal
        "hook": "Serveur plein à 100 % ? Trouve le coupable",
        "hook_sub": "5 commandes Linux, dans l'ordre",
        "tips": [
            ("df -h", "Quelle partition est pleine ? Commence toujours par là."),
            ("du -sh * | sort -h", "Les dossiers les plus lourds du répertoire courant, triés par taille."),
            ("find / -xdev -size +1G", "Tous les fichiers de plus de 1 Go, sans sortir de la partition."),
            ("ncdu /", "Un explorateur interactif de l'espace disque. Plus besoin de chercher à l'aveugle."),
            ("lsof +L1", "!Fichiers supprimés mais encore ouverts : l'espace n'est libéré qu'au redémarrage du process."),
        ],
    },
    {
        "slug": "05-ssh-astuces",
        "topic": "SSH",
        "accent": (168, 102, 240),  # violet
        "hook": "5 astuces SSH que personne ne t'a apprises",
        "hook_sub": "La dernière est un secret bien gardé",
        "tips": [
            ("ssh-copy-id user@serveur", "Copie ta clé publique sur le serveur. Fini les mots de passe."),
            ("Host prod\n  HostName 10.0.0.5\n  User admin", "Dans ~/.ssh/config : tu tapes juste « ssh prod »."),
            ("ssh -J bastion user@prive", "Rebondis via un bastion en une seule commande."),
            ("ssh -L 5432:localhost:5432 prod", "Un tunnel : la base de données distante devient accessible en local."),
            ("[Entrée] puis ~.", "Tue une session SSH figée sans fermer ton terminal."),
        ],
    },
]

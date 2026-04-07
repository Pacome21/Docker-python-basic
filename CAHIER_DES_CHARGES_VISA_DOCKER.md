# Cahier des charges — Application Python (Docker) et port série via NI-VISA Server

## 1. Contexte

Sur une machine **Windows 10**, **NI-VISA Runtime** et **VISA Server** (National Instruments) sont installés et opérationnels. L’équipement série est exposé localement (ex. **COM1**) et accessible côté NI-VISA sous une ressource de type ASRL.

L’objectif est de développer une **application Python conteneurisée** (image basée sur **Linux**). Le conteneur **n’a pas d’accès direct** au port COM de la machine hôte : la communication matérielle doit passer par le **protocole VISA côté serveur** exposé par NI-VISA sur Windows (ressources de type `visa://...`).

**Exemple de chaîne de ressource** (à titre illustratif ; l’identifiant machine et le nom logique peuvent varier selon l’installation) :

```text
visa://L-970-00-12/ASRL1::INSTR
```

- `L-970-00-12` : identifiant réseau / nom d’hôte tel que présenté par VISA Server (à confirmer dans l’environnement réel).
- `ASRL1::INSTR` : ressource série logique côté NI-VISA (équivalent fonctionnel de COM1 dans cet exemple).

## 2. Objectifs

1. Fournir un **script Python** exécuté dans Docker (Linux) capable d’**ouvrir** et de **fermer** une session VISA sur une ressource série, **sans pilote USB/Série dans le conteneur**, en s’appuyant sur **VISA Server** sur la station Windows.
2. La **ressource VISA** (chaîne complète, ex. `visa://hôte/ASRL1::INSTR`) doit être **passée en paramètre** (ligne de commande ou variable d’environnement — à trancher en conception détaillée).
3. Documenter les **prérequis réseau**, **pare-feu**, et **configuration NI-VISA** pour que le client Linux dans Docker atteigne le serveur Windows.

## 3. Périmètre fonctionnel

### 3.1 Fonctions attendues

| ID | Fonction | Description |
|----|----------|-------------|
| F1 | Ouverture de session | Établir une session VISA sur la ressource fournie (connexion au serveur distant + handle ouvert côté PyVISA). |
| F2 | Fermeture de session | Libérer proprement la session (close) pour ne pas laisser la ressource verrouillée côté serveur. |
| F3 | Paramétrage | Acceptation d’une **chaîne de ressource VISA** en argument (ex. `visa://.../ASRL1::INSTR`). |
| F4 | Mode d’emploi minimal | Affichage d’aide (`--help`) et messages d’erreur exploitables (échec réseau, ressource introuvable, timeout). |

### 3.2 Hors périmètre (version initiale)

- Protocole applicatif sur la ligne série (trames, débits, contrôle de flux au-delà de valeurs par défaut) — **sauf** si explicitement demandé ultérieurement.
- Interface graphique.
- Gestion multi-utilisateur ou file d’attente sur la même ressource.

## 4. Contraintes techniques

### 4.1 Environnement cible

- **Hôte** : Windows 10, NI-VISA + **VISA Server** actifs.
- **Conteneur** : Linux — image **Debian 13 (Trixie)** (`debian:trixie`), Python 3.x stable.
- **Bibliothèque** : **PyVISA** avec backend **VISA** compatible ressources `visa://` (NI-VISA côté serveur ; côté client Linux, utilisation typique du **IVI VISA** ou équivalent fourni par NI pour Linux, ou stack compatible — à valider lors de l’implémentation selon les paquets disponibles dans l’image).

### 4.2 Réseau

- Le conteneur doit pouvoir **résoudre et joindre** l’hôte Windows exposant VISA Server (nom `L-970-00-12` ou adresse IP).
- Ouvrir les **ports** requis par NI-VISA / VISA Server entre le sous-réseau Docker et l’hôte Windows (documentation NI ; souvent **TCP 35338** pour certaines versions — **à vérifier** pour la version installée).
- En Docker Desktop sous Windows, configurer le réseau pour que le conteneur ne soit pas isolé d’une manière qui empêche l’accès à l’hôte (ex. `host.docker.internal` ou réseau bridge avec route correcte).

### 4.3 Sécurité

- Pas de credentials dans le dépôt ; si authentification VISA Server : variables d’environnement ou secrets Docker.
- Journalisation sans données sensibles (pas de dump complet de trafic série en production sauf mode debug explicite).

## 5. Interfaces

### 5.1 Entrées

- **Argument obligatoire** : chaîne ressource VISA (ex. `visa://L-970-00-12/ASRL1::INSTR`).
- **Argument ou sous-commande** : action `open`, `close`, ou session interactive minimale (ouverture puis fermeture après action — à préciser dans la conception).

### 5.2 Sorties

- Code retour process : `0` succès, non-zéro en cas d’erreur.
- Messages stderr/stdout clairs pour diagnostic.

## 6. Qualité et livrables

### 6.1 Livrables

1. `Dockerfile` et éventuellement `docker-compose.yml` (optionnel mais recommandé pour variables d’environnement et réseau).
2. `requirements.txt` (ou équivalent) avec versions figées.
3. Script Python principal (ex. `visa_serial_session.py`).
4. **README** : prérequis NI-VISA sur Windows, test de connectivité, exemple de commande `docker run ...`.

### 6.2 Critères d’acceptation

- Sur la machine Windows cible, avec VISA Server démarré et la ressource `ASRL1` visible dans un utilitaire NI (ex. NI MAX), **depuis le conteneur** :
  - exécution d’une commande qui **ouvre** la session sur la chaîne `visa://.../ASRL1::INSTR` sans erreur ;
  - puis **fermeture** sans laisser d’erreur côté serveur ni fuite de handle (vérification par répétition d’ouverture/fermeture).
- Échec propre si le serveur est arrêté (message explicite, pas de blocage infini anonyme).

## 7. Risques et points à clarifier

1. **Compatibilité exacte** du backend VISA dans l’image Linux avec **NI VISA Server** Windows (version NI-VISA Runtime côté Windows vs bibliothèque IVI/PyVISA côté Linux).
2. **Ports et pare-feu** réels pour la version NI installée.
3. **Nom d’hôte** : `L-970-00-12` doit être résolu depuis le conteneur (DNS, fichier hosts, ou IP en dur en test uniquement).
4. **Partage de bus** : si un autre logiciel verrouille la ressource ASRL, l’application devra signaler l’erreur Resource busy.

## 8. Glossaire

| Terme | Signification |
|-------|-----------------|
| VISA | Virtual Instrument Software Architecture — couche d’abstraction pour instruments (dont ports série). |
| VISA Server | Service NI permettant l’accès distant aux ressources VISA de la machine Windows. |
| ASRL | Ressource « serial » dans la nomenclature VISA. |
| PyVISA | API Python pour piloter VISA. |

## 9. Implémentation livrée (écart par rapport au scénario `visa://` initial)

Le dépôt met en œuvre un **client PyVISA** dans Docker (**Debian Trixie**) avec **PyVISA-py** et **PyVISA-proxy**, **sans** installation du runtime NI-VISA Linux dans l’image. Un **serveur PyVISA-proxy** tourne sur la machine Windows (avec NI-VISA ou PyVISA-py local pour le COM). La chaîne passée au script est du type **`ASRL1::INSTR`** (ressource côté proxy) ; ce n’est **pas** le mode distant NI **`visa://...`**. Détails : [README.md](README.md).

---

**Document** : cahier des charges fonctionnel et technique — *à valider par le porteur du projet avant développement détaillé*.

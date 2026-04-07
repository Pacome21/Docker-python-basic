---
name: PyVISA-py sans NI Docker
overview: "Réponse courte : **non** pour un remplacement direct de `visa://…/ASRLn::INSTR` avec seulement PyVISA-py dans Docker — ce schéma repose sur le client **NI-VISA** (protocole distant). En revanche, **oui** sans driver NI **dans** le conteneur si l’on change l’architecture : **PyVISA-proxy** sur Windows (NI-VISA reste là-bas) ou **pont série → TCP** avec une ressource `TCPIP::…::SOCKET` gérée par PyVISA-py."
todos:
  - id: choose-arch
    content: "Valider Option A (PyVISA-proxy Windows) "
    status: completed
  - id: strip-ni-docker
    content: "Dockerfile: retirer ni-visa*.deb ; requirements: pyvisa-py (+ proxy si A)"
    status: completed
  - id: wire-rm-cli
    content: "visa_serial_session.py: ResourceManager @py ou proxy ; variables env ; messages erreur"
    status: completed
  - id: docs-compose
    content: "README + docker-compose: pare-feu, exemples ressources, plus de visa:// si A/B"
    status: completed
  - id: todo-1775525305553-1jwna8hw8
    content: Option A
    status: completed
isProject: false
---

# PyVISA-py sans installer NI-VISA dans Docker

## Réponse directe

**PyVISA-py ne sait pas parler au NI-VISA Server** avec des chaînes du type `visa://L-970-00-12/ASRL1::INSTR`. Ce format correspond au **mode « Remote NI-VISA »** (client qui utilise la pile IVI/NI pour joindre le serveur sur Windows). PyVISA-py implémente des classes VISA « locales » (série **directe** sur le Linux, USB, GPIB logiciel, **TCPIP INSTR/SOCKET**, etc.), pas ce protocole NI distant. La doc PyVISA sur les [noms de ressources](https://pyvisa.readthedocs.io/en/stable/introduction/names.html) décrit `visa://` comme lié aux connexions remote NI ; la [FAQ PyVISA-py](https://pyvisa-py.readthedocs.io/en/stable/faq.html) oriente plutôt Docker vers du **TCP/IP** quand le port physique n’est pas dans le conteneur.

Donc : **pas de solution « uniquement pyvisa-py + mêmes URIs `visa://` »** sans autre brique.

## Pistes réalisables **sans .deb NI dans l’image Docker**

### Option A — PyVISA-proxy sur Windows (recommandée si vous voulez garder une API PyVISA proche de l’existant)

- **Sur Windows** (là où NI-VISA et le COM existent déjà) : lancer un serveur [PyVISA-proxy](https://pyvisa-proxy.readthedocs.io/) qui utilise le backend NI-VISA **local** et expose les instruments au réseau.
- **Dans Docker** : PyVISA + le backend proxy (`host:port@proxy`), puis ouvrir la ressource telle qu’elle est vue **côté proxy** (souvent du style `ASRL1::INSTR` ou équivalent, à valider selon la config du proxy), **pas** `visa://Windows/...`.
- **NI-VISA dans Docker** : aucun ; **NI-VISA reste uniquement sur Windows**.

### Option B — Pont série → TCP (ser2net, socat, ou petit relai maison sur l’hôte)

- Exposer le port COM comme **socket TCP** joignable depuis le conteneur (`host.docker.internal` ou IP).
- Dans Docker : `ResourceManager('@py')` et ressource du type `**TCPIP::host::port::SOCKET`** (syntaxe exacte selon PyVISA / pyvisa-py).
- **Inconvénient** : vous ne utilisez plus VISA Server ni `visa://` ; il faut maintenir le pont et les réglages (baud rate côté outil qui ouvre le COM).

### Option C — Conteneur « léger » impossible pour `visa://` sans IVI

- Toute solution qui **conserve** uniquement `visa://serveur/ASRL1::INSTR` depuis Linux **sans** NI-VISA (ou autre implémentation IVI compatible) côté client n’est **pas** couverte par pyvisa-py seul.

## Impact sur votre dépôt actuel

Fichiers concernés si vous adoptez l’**option A** (`[Dockerfile](d:/Cursor/Docker-python-basic/Docker-python-basic/Dockerfile)`, `[requirements.txt](d:/Cursor/Docker-python-basic/Docker-python-basic/requirements.txt)`, `[visa_serial_session.py](d:/Cursor/Docker-python-basic/Docker-python-basic/visa_serial_session.py)`, `[README.md](d:/Cursor/Docker-python-basic/Docker-python-basic/README.md)`) :

- Retirer la copie / installation du `.deb` NI dans le Dockerfile ; base **Debian Trixie** inchangée ; conserver **venv + `pyvisa` + `pyvisa-py`** (+ dépendance client **proxy** si nécessaire selon la doc du package).
- Adapter `build_resource_manager()` : par défaut `ResourceManager('@py')` ou chaîne `VISAPROXY` / `PYVISA_PROXY` (nom exact des variables à aligner sur [PyVISA-proxy](https://pyvisa-proxy.readthedocs.io/)).
- CLI : soit conserver des sous-commandes `open` / `close`, soit documenter que l’argument ressource n’est plus `visa://…` mais la ressource **côté proxy** ou `TCPIP::…` selon l’option.
- README : prérequis Windows (démarrage du proxy, pare-feu sur le port proxy), exemples `docker compose`, lien vers limitation « plus de `visa://` direct dans le conteneur ».

Si vous choisissez l’**option B**, les changements sont similaires côté Docker (`@py` + ressource SOCKET) mais la doc et les exemples parlent de **bridge TCP** au lieu du proxy.

## Choix à trancher avant implémentation

- **Option A (proxy sur Windows)** vs **Option B (pont TCP)** : le proxy garde une couche VISA côté Windows la plus proche de NI MAX / ASRL ; le pont TCP est souvent plus simple côté réseau mais moins « VISA pur ».

Une fois l’option arrêtée, l’implémentation consiste surtout à **simplifier le Dockerfile** (plus de NI Linux) et à **recâbler le ResourceManager + la doc**.
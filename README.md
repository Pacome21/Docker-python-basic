# Application Python (Docker) — session VISA série via NI-VISA Server

Conteneur **Linux Ubuntu** avec **PyVISA** et le **runtime NI-VISA pour Linux**. Depuis Docker, ouverture / fermeture d’une ressource du type `visa://<hôte>/ASRLn::INSTR` en s’appuyant sur **VISA Server** installé sur une machine **Windows** (NI-VISA Runtime).

## Prérequis côté Windows

- **NI-VISA Runtime** et **VISA Server** actifs (National Instruments).
- La ressource série (ex. `ASRL1::INSTR` liée à COM1) visible dans **NI MAX** ou équivalent.
- **Pare-feu** : autoriser le trafic entrant vers le service VISA Server depuis le réseau atteint par Docker (port à confirmer pour votre version NI, souvent documenté aux alentours du port **35338** TCP — vérifiez la documentation NI-VISA correspondant à votre installation).
- Le nom d’hôte utilisé dans `visa://...` doit être **joignable et résolu** depuis le conteneur (DNS, nom NetBIOS si applicable, ou adresse IP).

## Prérequis pour construire l’image

1. Télécharger **NI-VISA pour Linux** (fichier **.deb**, architecture x64) depuis [NI-VISA — Downloads](https://www.ni.com/en-us/support/downloads/drivers/download.ni-visa.html) (compte NI requis).
2. Copier **exactement un** fichier `.deb` compatible dans la racine du dépôt, avec un nom correspondant au motif **`ni-visa*.deb`** (par exemple `ni-visa_24.8.0.49152-0+f123_amd64.deb`, nom indicatif).
3. **Versions** : privilégier une version NI-VISA Linux **proche** de celle du runtime Windows pour limiter les problèmes de compatibilité client/serveur.

Les fichiers `ni-visa*.deb` sont ignorés par Git (voir `.gitignore`) pour éviter de committer de gros binaires.

## Construction et exécution

```bash
docker compose build
```

Affichage de l’aide :

```bash
docker compose run --rm app
```

### Sous-commande `open`

Ouvre la session VISA et la maintient jusqu’à **Ctrl+C** (SIGINT) ou arrêt du conteneur (SIGTERM) ; la session est fermée dans un `finally`.

Remplacez la ressource par la vôtre. Avec **Docker Desktop** sur Windows, l’hôte peut souvent être atteint sous **`host.docker.internal`** :

```bash
docker compose run --rm -it app open "visa://host.docker.internal/ASRL1::INSTR"
```

Si votre serveur expose le nom d’ordinateur VISA (ex. `L-970-00-12`) et que ce nom est résolu depuis le réseau Docker :

```bash
docker compose run --rm -it app open "visa://L-970-00-12/ASRL1::INSTR"
```

### Sous-commande `close`

Réalise un **cycle court** : ouverture immédiate puis fermeture (test de connectivité et de bonne libération sans laisser de processus bloquant).

```bash
docker compose run --rm app close "visa://host.docker.internal/ASRL1::INSTR"
```

### Variables d’environnement

| Variable | Rôle |
|----------|------|
| `VISA_RESOURCE` | Ressource par défaut si l’argument positionnel est omis |
| `VISA_TIMEOUT_MS` | Timeout VISA en millisecondes (défaut : `10000`) |
| `PYVISA_LIBRARY` | Chemin explicite vers la bibliothèque VISA NI si la détection échoue |

Exemple avec ressource dans l’environnement :

```bash
set VISA_RESOURCE=visa://host.docker.internal/ASRL1::INSTR
docker compose run --rm -it app open
```

Sous Linux/macOS, utilisez `export` à la place de `set`.

### Backend VISA (`PYVISA_LIBRARY`)

Le script essaye dans l’ordre : **`PYVISA_LIBRARY`** (si définie), puis le backend **`@ni`**, puis la **détection automatique** de PyVISA.

Si l’import ou l’ouverture échoue avec une erreur de type *Cannot find VISA library* :

1. Vérifiez que l’installation du `.deb` s’est bien déroulée pendant le build.
2. Dans l’image (en neutralisant l’`ENTRYPOINT` du service) :  
   `docker compose run --rm --entrypoint python app -c "import pyvisa; print(pyvisa.ResourceManager('@ni'))"`  
   ou recherchez la bibliothèque :  
   `docker compose run --rm --entrypoint sh app -c "find /usr -name '*visa*.so' 2>/dev/null | head -20"`  
3. Définissez `PYVISA_LIBRARY` dans `docker-compose.yml` (section `environment`) ou sur la ligne de commande vers le fichier `.so` approprié (le chemin exact dépend de la version NI installée).

## Développement local hors Docker (optionnel)

Sur une machine Linux disposant déjà de NI-VISA et de Python, vous pouvez utiliser un **environnement virtuel** :

```bash
python3 -m venv .venv
.venv\Scripts\activate
# ou : source .venv/bin/activate
pip install -r requirements.txt
python visa_serial_session.py close "visa://hôte/ASRL1::INSTR"
```

Sous Windows, le script peut fonctionner avec PyVISA + NI-VISA local, mais le scénario cible du dépôt est le **client Linux dans Docker** vers **VISA Server sur Windows**.

## Limites

- Deux exécutions `docker compose run` distinctes ne partagent pas un même handle VISA : la commande **`close`** ne peut pas fermer la session d’un autre processus ; elle exécute un cycle ouverture / fermeture dans **la même** invocation.
- Le trafic applicatif série (baud rate, etc.) hors ouverture/fermeture n’est pas configuré dans cette version (voir le cahier des charges).

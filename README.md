# Public Minecraft Bot

Public is a Discord assistant for a private Minecraft Java server. This repository contains the reviewable CurseForge integration and offline tests. The server operator runs the Discord gateway and game server separately.

## From a request to a running world

1. A player on the access list sends the bot a direct message with a pack link or archive.
2. The bot checks the Minecraft version and loader, then resolves the required project and file IDs. It rejects missing or unavailable downloads.
3. For an unfamiliar pack, the owner receives a private review request. Approval applies to a single request and a fixed set of files.
4. The server checks the files again, backs up the test world and starts the approved profile. If startup fails, it attempts to restore the previous installation.
5. The requester receives the result and connection instructions privately.

## What this code does

The Python module below implements the metadata checks in step 2. It builds an inventory from a CurseForge manifest and the official [CurseForge API](https://docs.curseforge.com/rest-api/). It requests exact file records, checks availability and compatibility, and records the provider's file size and checksum for later verification. It never follows download links, installs files, runs a server or sends Discord messages.

The integration uses the Minecraft Java game ID and accepts Fabric packs. Pass the target game version and loader version explicitly. Supply a third-party CurseForge API key through your own backend secret store when calling the live metadata client. Never put credentials in the repository or a Discord message.

## Run the offline tests

Use Python 3.11 or later. No third-party packages, network access or credentials are required.

    python -m unittest -v

The fixtures use synthetic project IDs and file records. The tests cover exact version matching, optional entries, provider restrictions and mismatched metadata.

## Distribution and privacy

The service uses permitted files on the private game server. This repository contains no mod binaries, pack archives, player records, user identifiers, connection details, deployment scripts or private configuration. Mod authors retain control of their distribution settings. If a file is unavailable through the provider, the integration stops.

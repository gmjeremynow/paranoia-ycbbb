# The Yellow Clearance Black Box Blues, for Paranoia (GM Jeremy)

A Foundry VTT v14 module that converts the 1985 four-mission adventure *The Yellow Clearance Black Box Blues* by John M. Ford (West End Games) to the `paranoia-gmj` system.

**Personal use. Please keep this repo private:** PARANOIA is a trademark and the adventure is still under copyright. See Rights below.

## Install
Because a private repo can't be installed from a link, unzip `paranoia-ycbbb.zip` into `Data/modules/paranoia-ycbbb`. You need the Paranoia (GM Jeremy) system, 0.1.0 or later. Enable the module in a Paranoia world and accept the import. To import again later: Configure Settings, The Yellow Clearance Black Box Blues.

## Contents
- **Journals:** a GM guide, the four missions, and a separate Handouts journal (13 pages) to show to players
- **Actors:** the six pregenerated Troubleshooters, and 70 NPCs, bots and society teams, each with a token
- **Items:** the Black Box, Victor-I's 20 inventions, contraband and special weapons. Item text is safe for players. The catches are on a GM page
- **Tables:** rumours, commercials, sector encounters, contradictory orders, tunnel traps and hazards, inventions, shopping requests, road and off-road encounters
- **Scenes:** ten maps with walls, doors, lights, journal pins and placed tokens (ambushers and strike teams start hidden)
- **Macros:** Issue Perversity, Bad Microphone (garbles a line and posts it), Pirate Commercial, New Orders

## Conversion choices
- The scan this was made from has no GM screen, which is where the original printed NPC and bot statistics. **All NPC and bot ratings are the converter's own**, except bot skills given as percentages on the equipment lists, which are divided by five.
- Pregen skills are worked out from their original attributes. Specialties follow their old skill trees. Access 2 and the secret skill ratings are the converter's choice.
- The maps are new drawings from the book's layouts. Headquarters, the tunnel, the service station and the open road had no map in the book.
- The contradictory orders and shopping request tables are new.
- The full list is on the *Conversion Notes* page of the GM journal.

## Rebuilding
Edit `tools/cast.py`, `tools/journals.py`, `tools/maps.py` or `tools/tokens.py`. Run `tools/tokens.py` and `tools/maps.py` if the art changed (Python 3, Pillow, Playwright), then `tools/build.py` with the `paranoia-gmj` repo next to this one, or `PARANOIA_GMJ` set to its folder.

## Rights
*The Yellow Clearance Black Box Blues* was written by John M. Ford and published by West End Games. PARANOIA is a trademark of its owners. This is an unofficial conversion for personal use. The text is restated rather than copied, and the maps, tokens and handout pictures are original. No scans are included.

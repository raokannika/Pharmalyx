"""
PubChem Connector — fetches structured chemical and physicochemical properties from NCBI PubChem PUG REST API.
"""

from __future__ import annotations

import logging
import httpx
from typing import Dict, Any, Optional

logger = logging.getLogger("pharmalyx.connector.pubchem")


class PubChemConnector:
    """Async connector for NCBI PubChem PUG REST API."""

    BASE_URL = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"

    async def get_compound_properties(self, compound_name: str) -> Optional[Dict[str, Any]]:
        """Fetch physicochemical properties and identifiers for a compound name."""
        try:
            async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": "Pharmalyx/1.0"}) as client:
                # 1. Fetch properties
                props_url = (
                    f"{self.BASE_URL}/compound/name/{compound_name}/property/"
                    "IUPACName,MolecularFormula,MolecularWeight,CanonicalSMILES,InChI,InChIKey,"
                    "XLogP,TPSA,HBondDonorCount,HBondAcceptorCount,RotatableBondCount/JSON"
                )
                r = await client.get(props_url)
                if r.status_code != 200:
                    logger.warning(f"PubChem property lookup returned status {r.status_code} for '{compound_name}'")
                    return None

                data = r.json()
                props = data.get("PropertyTable", {}).get("Properties", [{}])[0]
                cid = props.get("CID")

                # 2. Fetch synonyms
                synonyms = []
                if cid:
                    try:
                        syn_url = f"{self.BASE_URL}/compound/cid/{cid}/synonyms/JSON"
                        r_syn = await client.get(syn_url)
                        if r_syn.status_code == 200:
                            syn_data = r_syn.json()
                            synonyms = syn_data.get("InformationList", {}).get("Information", [{}])[0].get("Synonym", [])
                    except Exception as e:
                        logger.debug(f"PubChem synonym fetch exception for CID {cid}: {e}")

                # Extract CAS if present in synonyms
                cas_number = None
                for s in synonyms:
                    if len(s.split("-")) == 3 and s.replace("-", "").isdigit():
                        cas_number = s
                        break

                return {
                    "cid": cid,
                    "generic_name": compound_name.capitalize(),
                    "synonyms": synonyms[:5] if synonyms else [],
                    "cas_number": cas_number,
                    "iupac_name": props.get("IUPACName"),
                    "molecular_formula": props.get("MolecularFormula"),
                    "molecular_weight": str(props.get("MolecularWeight")),
                    "canonical_smiles": props.get("ConnectivitySMILES") or props.get("CanonicalSMILES"),
                    "inchi": props.get("InChI"),
                    "inchikey": props.get("InChIKey"),
                    "xlogp": props.get("XLogP"),
                    "tpsa": props.get("TPSA"),
                    "hbond_donors": props.get("HBondDonorCount"),
                    "hbond_acceptors": props.get("HBondAcceptorCount"),
                    "rotatable_bonds": props.get("RotatableBondCount"),
                }
        except Exception as e:
            logger.warning(f"PubChem lookup failed for '{compound_name}': {e}")
            return None

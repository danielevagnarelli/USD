"""
usd_inspector.py

Pure USD logic for discovering and modifying variant sets in a stage.
This module knows nothing about the UI — it only reads and writes USD data.

A UI layer can call:
    stage = open_stage(path)
    data  = find_variant_sets(stage)        # what variants exist?
    set_variant_selection(stage, prim_path, vset_name, value)   # change one
    save_stage(stage)                        # write back to disk
"""

from pxr import Usd


def open_stage(file_path):
    """
    Open a USD file and return the stage.
    Returns None if the file cannot be opened (missing, malformed, or a
    layer it depends on cannot be resolved) rather than raising, so a UI
    can report the problem cleanly instead of crashing.
    """
    try:
        stage = Usd.Stage.Open(file_path)
    except Exception:
        return None
    return stage


def find_variant_sets(stage):
    """
    Walk every prim in the stage and collect all variant sets.

    Returns a list of dictionaries, one per variant set found:
        [
            {
                "prim_path":  "/SoulLantern/Glow",
                "set_name":   "GlowColor",
                "options":    ["green", "purple", "blue", "red"],
                "selected":   "green",
            },
            ...
        ]
    """
    results = []

    # Traverse() yields every prim in the stage, depth-first.
    for prim in stage.Traverse():

        # Ask this prim for its variant sets.
        variant_sets = prim.GetVariantSets()

        # GetNames() returns the names of all variant sets on this prim.
        # Most prims have none, so this loop usually does nothing.
        for set_name in variant_sets.GetNames():

            vset = variant_sets.GetVariantSet(set_name)

            results.append({
                "prim_path": str(prim.GetPath()),
                "set_name":  set_name,
                "options":   vset.GetVariantNames(),
                "selected":  vset.GetVariantSelection(),
            })

    return results


def set_variant_selection(stage, prim_path, set_name, value):
    """
    Change the selected variant for a given variant set on a given prim.
    Returns True on success, False if the prim or set could not be found.
    """
    prim = stage.GetPrimAtPath(prim_path)
    if not prim.IsValid():
        return False

    vset = prim.GetVariantSets().GetVariantSet(set_name)
    if not vset:
        return False

    vset.SetVariantSelection(value)
    return True


def save_stage(stage):
    """Write the current stage (including variant selections) back to disk."""
    stage.GetRootLayer().Save()


def _collect_prim_state(prim):
    """
    Snapshot every authored attribute value and relationship target on a prim.
    Returns a dict keyed by a readable property name:
        {
            "radius":                      1.5,
            "primvars:displayColor":       [(0.9, 0.1, 0.1)],
            "[rel] material:binding":      ["/SoulLantern/Materials/Glow_red"],
        }
    Relationships are prefixed with "[rel]" so they're distinguishable from
    attributes in the diff. This is what lets us catch material bindings,
    which are relationships rather than plain attributes.
    """
    state = {}

    for attr in prim.GetAttributes():
        if attr.HasAuthoredValue():
            state[attr.GetName()] = attr.Get()

    for rel in prim.GetRelationships():
        targets = rel.GetTargets()
        if targets:
            state[f"[rel] {rel.GetName()}"] = [str(t) for t in targets]

    return state


def describe_variant_effects(stage, prim_path, set_name):
    """
    Determine what each option of a variant set actually changes.

    For each option, the owning prim and all its descendants are snapshotted,
    then values that DIFFER across options are reported — automatically
    discovering what the variant controls, wherever in the subtree it lands.

    Returns:
        {
            "options": ["green", "purple", "blue", "red"],
            "changes": [
                {
                    "prim":     "/SoulLantern/Glow/GlowLight",
                    "property": "inputs:color",
                    "values":   {"green": (0.2,0.9,0.4), "red": (0.9,0.1,0.1), ...},
                },
                ...
            ],
        }
    Returns None if the prim or variant set cannot be found.
    """
    prim = stage.GetPrimAtPath(prim_path)
    if not prim.IsValid():
        return None

    vset = prim.GetVariantSets().GetVariantSet(set_name)
    if not vset:
        return None

    options = vset.GetVariantNames()
    original = vset.GetVariantSelection()

    # The subtree we watch: the owning prim plus every descendant.
    watched_prims = [prim] + list(Usd.PrimRange(prim))
    # PrimRange includes `prim` itself, so de-duplicate by path.
    seen = set()
    unique_prims = []
    for p in watched_prims:
        if str(p.GetPath()) not in seen:
            seen.add(str(p.GetPath()))
            unique_prims.append(p)

    # snapshots[option][prim_path] = {property: value}
    snapshots = {}
    for option in options:
        vset.SetVariantSelection(option)
        snapshots[option] = {
            str(p.GetPath()): _collect_prim_state(p) for p in unique_prims
        }

    # Restore the original selection so we don't leave the stage modified.
    vset.SetVariantSelection(original)

    # Diff: for each (prim, property), gather the value under each option.
    # Keep only those where not all values are identical.
    changes = []
    for p in unique_prims:
        ppath = str(p.GetPath())
        # Union of all property names seen across options for this prim.
        prop_names = set()
        for option in options:
            prop_names.update(snapshots[option][ppath].keys())

        for prop in sorted(prop_names):
            values = {
                option: snapshots[option][ppath].get(prop)
                for option in options
            }
            distinct = {repr(v) for v in values.values()}
            if len(distinct) > 1:  # the property varies across options
                changes.append({
                    "prim":     ppath,
                    "property": prop,
                    "values":   values,
                })

    return {"options": options, "changes": changes}


# ---------------------------------------------------------------------------
# Command-line test: run this file directly to inspect a USD file.
#   python src/usd_inspector.py path/to/file.usda
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python usd_inspector.py <path-to-usd-file>")
        sys.exit(1)

    path = sys.argv[1]
    stage = open_stage(path)

    if stage is None:
        print(f"Could not open: {path}")
        sys.exit(1)

    sets = find_variant_sets(stage)

    if not sets:
        print("No variant sets found in this stage.")
    else:
        print(f"Found {len(sets)} variant set(s):\n")
        for s in sets:
            print(f"  Prim:     {s['prim_path']}")
            print(f"  Set:      {s['set_name']}")
            print(f"  Options:  {s['options']}")
            print(f"  Selected: {s['selected']}")
            print()

        # For each variant set, show what its options actually change.
        print("=" * 60)
        print("What each variant changes:")
        print("=" * 60)
        for s in sets:
            effects = describe_variant_effects(
                stage, s["prim_path"], s["set_name"]
            )
            print(f"\n{s['prim_path']}  —  {s['set_name']}")
            if not effects["changes"]:
                print("  (no differing properties detected)")
                continue
            for change in effects["changes"]:
                print(f"  {change['prim']}  .  {change['property']}")
                for option, value in change["values"].items():
                    print(f"      {option:<10} -> {value}")
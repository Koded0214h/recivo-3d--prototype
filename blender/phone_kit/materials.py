"""PBR materials, glTF-exportable (image textures only)."""
import os
import bpy

TEX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "phone_textures")

# name: (rgb, metallic, roughness, extras)
M = {
    "titanium": ((.50, .47, .43), 1, .34, dict(nrm="grain_nrm", ns=.5)),
    "titanium_polish": ((.56, .53, .49), 1, .16, {}),
    "hole_wall": ((.045, .043, .04), 1, .42, {}),
    "antenna_band": ((.30, .285, .265), 0, .42, {}),
    "aluminium": ((.60, .61, .63), 1, .46, dict(nrm="cast_nrm", ns=.6)),
    "aluminium_cut": ((.72, .73, .75), 1, .26, {}),
    "steel": ((.66, .65, .63), 1, .30, dict(nrm="brushed_nrm", ns=.8)),
    "steel_polish": ((.74, .73, .71), 1, .14, {}),
    "nickel": ((.66, .63, .58), 1, .27, dict(nrm="brushed_nrm", ns=.5)),
    "screw_steel": ((.62, .61, .60), 1, .22, {}),
    "screw_black": ((.10, .10, .105), 1, .34, {}),
    "copper": ((.93, .50, .32), 1, .26, {}),
    "copper_dimple": ((.90, .50, .33), 1, .30, dict(nrm="dimple_nrm", ns=.8)),
    "gold": ((1.0, .72, .34), 1, .24, {}),
    "tin": ((.78, .78, .77), 1, .32, {}),
    "brass": ((.80, .60, .30), 1, .30, {}),
    "back_glass": ((.030, .058, .100), 0, .36, dict(nrm="grain_nrm", ns=.35)),
    "plateau_glass": ((.026, .050, .088), 0, .07, dict(coat=1.)),
    "back_print": ((.012, .014, .018), 0, .5, {}),
    "logo_metal": ((.52, .58, .66), 1, .18, {}),
    "back_text": ((.16, .21, .28), 0, .5, {}),
    "cover_glass": ((0, 0, 0), 0, .03, dict(glass=True)),
    "sapphire": ((0, 0, 0), 0, .03, dict(glass=True)),
    "black_print": ((.004, .004, .005), 0, .22, {}),
    "oled": ((.004, .004, .005), 0, .85, {}),  # bonded to the glass, so it has no shine of its own
    "screen_on": ((0, 0, 0), 0, .10, dict(emit="screen", es=1.)),
    "screen_dot": ((.1, .5, .9), 0, .3, {}),
    "oled_edge": ((.03, .03, .035), 0, .3, {}),
    "lens_barrel": ((.012, .012, .013), 0, .42, {}),
    "lens_ring": ((.09, .09, .095), 1, .24, {}),
    "lens_glass": ((.006, .007, .016), 0, .02, dict(coat=1., film=True)),
    "lens_deep": ((.02, .012, .05), .3, .05, dict(coat=1., film=True)),
    "ir_glass": ((.018, .004, .006), 0, .04, dict(coat=1.)),
    "graphite": ((.055, .056, .06), .55, .48, dict(nrm="grain_nrm", ns=.5)),
    "plastic_black": ((.016, .016, .018), 0, .46, dict(nrm="cast_nrm", ns=.25)),
    "plastic_gloss": ((.012, .012, .014), 0, .18, {}),
    "connector_black": ((.022, .021, .021), 0, .40, {}),
    "ceramic": ((.80, .79, .76), 0, .38, {}),
    "mlcc": ((.36, .235, .145), 0, .48, {}),
    "mlcc_dark": ((.21, .165, .13), 0, .46, {}),
    "resistor": ((.014, .014, .016), 0, .32, {}),
    "inductor": ((.085, .087, .092), .2, .52, {}),
    "epoxy": ((.018, .018, .02), 0, .45, {}),
    "silicon": ((.045, .055, .075), .4, .16, {}),
    "solder": ((.72, .72, .71), 1, .24, {}),
    "pcb_top": ((1, 1, 1), 0, .4, dict(col="pcb_col", orm="pcb_orm", nrm="pcb_nrm", ns=1.)),
    "pcb_bottom": ((1, 1, 1), 0, .4, dict(col="pcb_bottom_col", orm="pcb_bottom_orm")),
    "pcb_edge": ((.10, .13, .075), 0, .6, {}),
    "flex_black": ((1, 1, 1), 0, .34, dict(col="flex_black_col", nrm="flex_nrm", ns=.5)),
    "flex_amber": ((1, 1, 1), 0, .28, dict(col="flex_amber_col", nrm="flex_nrm", ns=.5)),
    "kapton": ((.62, .27, .045), 0, .2, dict(coat=.4)),
    "tape_black": ((.02, .02, .022), 0, .3, {}),
    "battery_label": ((1, 1, 1), 0, .42, dict(col="battery", nrm="grain_nrm", ns=.15)),
    "battery_bad": ((1, 1, 1), 0, .36, dict(col="battery_bad", nrm="cast_nrm", ns=.25)),
    "crack": ((.86, .89, .92), 0, .35, {}),
    "shard": ((1, 1, 1), 0, .03, dict(alpha=.10)),
    "shard_white": ((.82, .86, .90), 0, .25, dict(alpha=.34)),
    "stand_paint": ((.16, .18, .21), .2, .42, dict(nrm="cast_nrm", ns=.5)),
    "cable_white": ((.80, .81, .81), 0, .42, {}),
    "bank": ((.045, .075, .12), 0, .34, dict(nrm="grain_nrm", ns=.4)),
    "mat": ((1, 1, 1), 0, .82, dict(col="mat", nrm="cast_nrm", ns=.4)),
    "mat_line": ((.62, .68, .74), 0, .8, {}),
    "oak": ((1, 1, 1), 0, .5, dict(col="oak", nrm="oak_nrm", ns=.6)),
    "pouch": ((.032, .033, .036), 0, .34, dict(nrm="cast_nrm", ns=.3)),
    "pouch_foil": ((.55, .56, .58), 1, .32, dict(nrm="cast_nrm", ns=.5)),
    "adhesive_tab": ((.84, .84, .82), 0, .5, {}),
    "rubber": ((.022, .022, .024), 0, .78, {}),
    "seal": ((.055, .055, .06), 0, .6, {}),
    "foam": ((.05, .05, .054), 0, .92, dict(nrm="cast_nrm", ns=.8)),
    "thermal_pad": ((.30, .33, .38), 0, .8, {}),
    "ferrite": ((.052, .05, .05), .1, .62, dict(nrm="grain_nrm", ns=.5)),
    "magnet": ((.62, .62, .64), 1, .2, {}),
    "mesh": ((1, 1, 1), .6, .4, dict(col="mesh_col", nrm="mesh_nrm", ns=1.)),
    "phosphor": ((.95, .76, .12), 0, .5, {}),
    "flash_lens": ((.90, .88, .80), 0, .12, dict(coat=1.)),
    "coax_black": ((.02, .02, .022), 0, .38, {}),
    "pet_white": ((.78, .79, .78), 0, .45, {}),
    "sim_card": ((1, 1, 1), 0, .35, dict(col="sim")),
    "lbl_display": ((1, 1, 1), 0, .45, dict(col="lbl_display")),
    "lbl_haptic": ((1, 1, 1), .85, .34, dict(col="lbl_haptic")),
    "lbl_earpiece": ((1, 1, 1), .85, .34, dict(col="lbl_earpiece")),
    "lbl_speaker": ((1, 1, 1), 0, .46, dict(col="lbl_speaker")),
    "lbl_shield": ((1, 1, 1), 0, .45, dict(col="lbl_shield")),
    "lbl_cam": ((1, 1, 1), .0, .3, dict(col="lbl_cam")),
}


def _params(name):
    if name in M:
        return M[name]
    if name.startswith("chip_"):
        cid = name[5:]
        csp = cid in ("pmic2", "lpddr_pwr", "rfic", "codec", "chg", "nfc", "uwb", "amp")
        if cid == "wifi":
            return ((1, 1, 1), .9, .34, dict(col=name))
        return ((1, 1, 1), .25 if csp else 0, .2 if csp else .46, dict(col=name))
    raise KeyError(name)


def get(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    col, metal, rough, x = _params(name)
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough

    def img(f, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(TEX, f + ".png"), check_existing=True)
        n.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        return n
    if "col" in x:
        nt.links.new(img(x["col"], False).outputs[0], b.inputs["Base Color"])
    if "orm" in x:
        s = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(img(x["orm"], True).outputs[0], s.inputs[0])
        nt.links.new(s.outputs["Green"], b.inputs["Roughness"])
        nt.links.new(s.outputs["Blue"], b.inputs["Metallic"])
    if "nrm" in x:
        n = nt.nodes.new("ShaderNodeNormalMap")
        n.inputs["Strength"].default_value = x.get("ns", 1)
        nt.links.new(img(x["nrm"], True).outputs[0], n.inputs["Color"])
        nt.links.new(n.outputs[0], b.inputs["Normal"])
    if "emit" in x:
        nt.links.new(img(x["emit"], False).outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = x["es"]
    if x.get("coat"):
        b.inputs["Coat Weight"].default_value = x["coat"]
        b.inputs["Coat Roughness"].default_value = .02
    if x.get("glass") or "alpha" in x:  # src/scene/Bench.tsx gives these their reflections
        b.inputs["Alpha"].default_value = x.get("alpha", .05)
    if x.get("film") and "Thin Film Thickness" in b.inputs:
        b.inputs["Thin Film Thickness"].default_value = 380
        b.inputs["Thin Film IOR"].default_value = 1.7
    return m

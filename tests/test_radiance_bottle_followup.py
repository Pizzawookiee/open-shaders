import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RR = ROOT / "features/Radiance Reflections/Shaders/RadianceReflections"


class RadianceBottleFollowupTests(unittest.TestCase):
    def test_directional_rough_reflection_bindings(self):
        cpp = (ROOT / "src/Features/RadianceReflections.cpp").read_text()
        header = (ROOT / "src/Features/RadianceReflections.h").read_text()
        common = (RR / "Common.hlsli").read_text()
        probes = (RR / "Probes.hlsli").read_text()
        resolve = (RR / "ResolveCS.hlsl").read_text()
        producer = (ROOT / "src/Features/RadianceCascades.cpp").read_text()
        self.assertIn("float RcStrength;", header)
        self.assertIn("float RcStrength;", common)
        self.assertIn("RcCascade1 : register(t23)", probes)
        self.assertIn("RcCascade1Share : register(t24)", probes)
        self.assertIn("kProbeRcCascade = 8", probes)
        self.assertIn("RcCascadeGain", resolve)
        self.assertIn("probes.cascade1 && probes.cascade1Share", cpp)
        self.assertIn("CSSetShaderResources(18, 7, extras)", cpp)
        self.assertIn("CSSetShaderResources(18, 7, nullSRVs)", cpp)
        self.assertIn("if (packed && settings.CascadeCount > 1)", producer)
        self.assertIn("probeSources.cascade1 = texCascade[write]->srv.get()", producer)
        self.assertIn("probeSources.cascade1Share = texCascadeShare[write]->srv.get()", producer)
        slots = re.findall(r"register\(t(\d+)\)", resolve + probes + (RR / "Terrain.hlsli").read_text())
        self.assertEqual(len(slots), len(set(slots)))
        self.assertNotIn("17", slots)
        self.assertIn("FullNormalRoughness : register(t5)", (RR / "PackCS.hlsl").read_text())

    def test_terrain_bounds_selection(self):
        common = (ROOT / "package/Shaders/Common/ReflectionTerrain.hlsli").read_text()
        cpp = (ROOT / "src/Features/RadianceReflections.cpp").read_text()
        for path, flags in ((RR / "Terrain.hlsli", "TerrainFlags"),
                            (ROOT / "package/Shaders/Water.hlsl", "RrWaterFlags")):
            text = path.read_text()
            self.assertNotIn("ReflectionTerrainBoundsReady", text)
            self.assertRegex(text, rf"if \(\({flags} & 64u\) != 0u\)\s+hitT = TraceReflectionTerrainBounded")
            self.assertRegex(text, r"else\s+hitT = TraceReflectionTerrain\(")
        self.assertNotIn("ReflectionTerrainBoundsReady", common)
        self.assertIn("height.Width < 2 || height.Height < 2", cpp)
        self.assertIn("if (!tex->srv || !tex->uav)", cpp)
        self.assertIn("boundsSource.get() == terrainHeight", cpp)
        self.assertIn("boundsSource.get() == views[0]", cpp)
        self.assertRegex(cpp, r"if \(views\[2\]\)\s+cb.flags \|= 64u;")


if __name__ == "__main__":
    unittest.main()

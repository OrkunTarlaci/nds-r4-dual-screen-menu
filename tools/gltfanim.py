"""GLB iskelet animasyonu: dugum agaci, animasyon ornekleme, kemik (deri) matrisleri."""
import json, struct
import numpy as np


class Glb:
    def __init__(self, path):
        raw = open(path, "rb").read(); n = struct.unpack("<I", raw[12:16])[0]
        self.J = json.loads(raw[20:20 + n]); self.BIN = raw[28 + n:]
        J = self.J; self.parent = {}
        for i, nd in enumerate(J["nodes"]):
            for c in nd.get("children", []): self.parent[c] = i
        sk = J["skins"][0]; self.joints = sk["joints"]; self.names = [J["nodes"][k]["name"].rsplit("_", 1)[0] for k in self.joints]
        self.ibm = self.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        self.clips = {a.get("name"): a for a in J.get("animations", [])}

    def acc(self, i):
        a = self.J["accessors"][i]; v = self.J["bufferViews"][a["bufferView"]]
        dt = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        c = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0); w = np.dtype(dt).itemsize * c; st = v.get("byteStride", w)
        r = np.stack([np.frombuffer(self.BIN, dt, c, o + k * st) for k in range(a["count"])]).astype(float)
        if a.get("normalized"): r /= {"i1": 127, "u1": 255, "<i2": 32767, "<u2": 65535}.get(dt, 1)
        return r

    def length(self, clip):
        return max(self.acc(s["input"]).max() for s in self.clips[clip]["samplers"])

    def trs(self, clip, t):
        """dugum -> (T, R, S); animasyonda olmayanlar dinlenme durusunda"""
        out = {}
        for i, nd in enumerate(self.J["nodes"]):
            if "matrix" in nd: out[i] = np.array(nd["matrix"]).reshape(4, 4).T
            else: out[i] = [np.array(nd.get("translation", (0, 0, 0)), float), np.array(nd.get("rotation", (0, 0, 0, 1)), float), np.array(nd.get("scale", (1, 1, 1)), float)]
        if clip:
            a = self.clips[clip]
            for ch in a["channels"]:
                s = a["samplers"][ch["sampler"]]; tm = self.acc(s["input"])[:, 0]; v = self.acc(s["output"]); n = ch["target"]["node"]; p = ch["target"]["path"]
                if p == "weights" or isinstance(out[n], np.ndarray): continue
                tt = min(max(t, tm[0]), tm[-1]); k = max(0, min(len(tm) - 2, np.searchsorted(tm, tt) - 1)) if len(tm) > 1 else 0
                if len(tm) == 1: val = v[0]
                elif s.get("interpolation", "LINEAR") == "STEP": val = v[k]
                else:
                    u = (tt - tm[k]) / max(tm[k + 1] - tm[k], 1e-9); a0, a1 = v[k], v[k + 1]
                    if p == "rotation":
                        if a0 @ a1 < 0: a1 = -a1
                        val = a0 * (1 - u) + a1 * u; val /= np.linalg.norm(val)
                    else: val = a0 * (1 - u) + a1 * u
                out[n][{"translation": 0, "rotation": 1, "scale": 2}[p]] = val
        return out

    @staticmethod
    def mat(t):
        if isinstance(t, np.ndarray): return t
        T, q, S = t; x, y, z, w = q
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        M = np.eye(4); M[:3, :3] = R * S; M[:3, 3] = T; return M

    def skin(self, clip, t, mesh=False):
        """her kemik icin 4x4: bind-durus kosesini o andaki konuma tasir. mesh: sonuc dunya yerine modelin kendi uzayinda
        (deri, agacin kok olceklerini de tasiyorsa; dinlenme durusunda birim matrise yakin cikar)"""
        L = self.trs(clip, t); W = {}
        def world(i):
            if i not in W: W[i] = (world(self.parent[i]) if i in self.parent else np.eye(4)) @ self.mat(L[i])
            return W[i]
        S = np.array([world(j) @ b for j, b in zip(self.joints, self.ibm)])
        if mesh:
            mn = next(i for i, nd in enumerate(self.J["nodes"]) if "skin" in nd)
            S = np.linalg.inv(world(mn)) @ S
        return S

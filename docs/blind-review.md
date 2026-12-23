# What can you reconstruct from the print alone?

[Read the Rev B PDF](../examples/flange/after.pdf) before opening the STEP file. A fresh AI reviewer was given just the PDF, without the model, prompts from the design discussion, marked reports or manufacturing cards. The notes below summarise the reading and the follow-up comparison. This is a teaching exercise with one reader.

## Findings

| Item | Independently read from B | Cross-check |
|---|---|---|
| Part and section | 45 steel, first angle, axial section B-B through two opposed holes | The section letter B identifies a cutting plane. A is the datum. |
| Outside | Nose Ø80h6 × 16, hub Ø96, flange Ø180 × 22, overall 84 | Hub length 46 is derived. The 16 mm step is outside. |
| Inside | Ø64 recess 12 deep at the nose, main bore Ø52H7 | The bore is 72 long. The internal and external shoulders are offset by 4 mm. |
| Bolt circle | 8 × Ø14 through on Ø146±0.05, equally spaced. Ø22 flat-bottom counterbores 6 deep from the hub side | 45° is the nominal spacing calculated from eight holes. Angular clocking of the whole pattern is unspecified. |
| Form and orientation | Bore cylindricity 0.01, nose radial circular runout 0.02 to A, rear face perpendicularity 0.03 to A | A comes from the Ø52 straight bore, excluding the transition. The single arrow calls for circular runout. |
| Texture | Ra 1.6 µm on the main bore, nose OD and rear face. Remaining surfaces Ra 3.2 µm | The cards use R as a process label for the rear face. It adds no drawing datum. |

The reconstructed nominal geometry agrees with the [example model](geometry.md). The reader also identified the intentional training restriction.

**What remains open?** The pitch-circle diameter tolerance does not define a positional tolerance zone for each hole relative to A. The drawing gives no such frame. Keep that acceptance question open until assembly requirements, inspection method and datum choices are established. A clear PDF cannot supply missing design intent. No tolerance value was inferred.

## 独立读图记录

将 [B 版工程图](../examples/flange/after.pdf) 单独交给没有设计上下文的 AI 审图员，先记录读图结果，再与模型及图卡对照。

- 能区分外圆台阶长 16 与内孔台阶深 12，推算出台肩错开 4、中间外圆长 46、主孔长 72。推算值没有作为新增控制尺寸。
- 能读出 8 个通孔沿 Φ146±0.05 分布圆均布，从轮毂侧锪平底孔。45° 来源于 360° 除以 8，图上没有独立周向定位特征。
- 正确识别 Φ52 直孔轴线为 A，主孔圆柱度 0.01、前端 Φ80h6 外圆对 A 的径向圆跳动 0.02、法兰背面对 A 的垂直度 0.03。三处 Ra 1.6，其余 Ra 3.2。B-B 为剖切代号。
- **保留问题**　分布圆直径公差不能直接作为八孔相对 A 的位置度验收条件。图纸没有给出这项公差框，也不能从均布或未注角度公差推得。需要结合装配功能、基准及检验方案另行决定。

本例记录一次 AI 独立读图结果。图中已注明“教学示例，禁止加工”。

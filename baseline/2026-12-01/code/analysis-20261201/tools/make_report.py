from pathlib import Path
import json,html,hashlib,collections,re
R=Path(__file__).resolve().parents[1]
esc=html.escape
def table(headers,rows):
 return '<div class="table"><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def link(url,text):return f'<a href="{url}">{text}</a>'
def fig(name,caption):return f'<figure><a href="images/{name}.png"><img src="images/{name}.png" loading="lazy"></a><figcaption>{caption} · 点击查看大图</figcaption></figure>'
d=json.loads((R/'t3.json').read_text(encoding='utf-8'));ms=[e for e in d['entities'] if e['block']=='*Model_Space']
s=json.loads((R/'t3-summary.json').read_text(encoding='utf-8'));o=json.loads((R/'original-summary.json').read_text(encoding='utf-8'))
gh=json.loads((R/'github-evidence.json').read_text(encoding='utf-8'))
sha={x['repo']:x['sha'] for x in gh['commits']}
def repo(r,p=''):
 return 'https://github.com/'+r+('/blob/'+sha[r]+'/'+p if p else '')
parts=[]
parts.append('''<header><div class="eyebrow">DWG → 结构模型 · 决策分析 · 2026-12-01</div><h1>S-1#楼：值得先做结构 BIM 试点</h1><p class="lead">推荐以原生 CAD 矢量与文字为依据，建立经过复核的构件清单，再生成 IFC 与可浏览的三维模型。当前资料足以启动试点，尚不能承诺整栋一键准确建模或直接获得可用于设计计算的模型。</p><div class="badges"><span>已实读 2 份 DWG</span><span>28 张图签</span><span>原文件哈希未变</span><span>本次交付为分析，未生成结构模型</span></div></header>
<nav><a href="#dwg">DWG 核查</a><a href="#project">项目与层高</a><a href="#risk">关键难点</a><a href="#github">GitHub 经验</a><a href="#route">路线比较</a><a href="#output">建模成果</a><a href="#pilot">试点与验收</a><a href="#decision">决策事项</a></nav>''')
parts.append('''<section><h2>先看判断依据</h2><div class="cards"><article><h3>输入条件较好</h3><p>普通 CAD 实体、文字、尺寸、轴网和分专业图层均可读取；有多个楼层的平面和配筋详图，不需要先把整图降为图片做识别。</p></article><article><h3>主要工作在图纸理解</h3><p>同一结构在平面、梁图、板图中重复出现；楼层、局部标高、断面、引线及详图要建立关联。生成三维实体只是后段步骤。</p></article><article><h3>先交付可核查的 BIM</h3><p>第一目标是按楼层组织、可查看属性、可追溯回 DWG 的梁、柱、墙、板与基础。钢筋深化和受力分析分别立项。</p></article></div></section>''')
parts.append('<section id="dwg"><h2>一、DWG 实际核查</h2><p>对象为 <code>E:\\00DWG\\S-1#楼_t3.dwg</code>，同时只读比较同目录 <code>S-1#楼.dwg</code>。两个源文件均为只读属性；在独立暂存副本中运行 AutoCAD 2020 Core Console，使用 .NET 数据库接口读取并导出 DXF。用户已打开的 AutoCAD 窗口未被操作。</p>')
parts.append(table(['项目','_t3 版','原版 / 判断'],[
['文件大小','2,226,661 字节','3,033,622 字节'],
['DWG 文件头','AC1018','AC1027；这是文件格式标识，不代表图纸设计版本'],
['单位','毫米，Metric','两份一致；标高文字另有米制'],
['模型空间直接实体','16,538','16,274；这些不是建筑构件数量'],
['直接文字对象','6,127','5,996；包含说明、图签、配筋等'],
['直接标注对象','1,788','两份均为 1,707 个旋转标注 + 81 个对齐标注'],
['图层 / 块定义','265 层 / 2,262 块定义','模型空间实际使用 84 个图层；块定义含尺寸缓存和重复内容'],
['模型空间直接块参照','306','302；必须处理嵌套变换与重复引用'],
['代理对象','全块表扫描未发现 ProxyEntity','原版共 474 个代理实体记录，其中直接模型空间 112 个'],
['外部参照','未发现外参块','不等于整套设计资料齐全'],
['三维实体','未发现 Solid3d 等实体','模型空间包围盒 Z 绝对值最大约 0.0000028 mm，属于二维图面'],
['提取异常','原生扫描记录 errors=[]','DXF 展开预览有动态块辅助数据复制警告，未写回源图']]))
parts.append('''<p><strong>输入选择：</strong>优先以 <code>_t3</code> 做几何与文字提取；保留原版用于语义核对。原版代理类包括 <code>TDbWall</code>、<code>TDbColumn</code>、标高、轴号及文字等，说明原图保留了天正类自定义对象。原版中 60 条 TDbWall、20 条 TDbColumn 是块表对象记录，不能作为整栋墙柱数量。转 T3 后可读性更好，但参数化语义可能已退化。两版实体数量不同，不能宣称已证明转换无损。</p>
<p><strong>已核验：</strong>两份源图扫描前后 SHA-256 相同；原生扫描和 DXF 解析均成功。本次检查未执行修复、保存、正式三维建模或受力计算。</p>''')
parts.append(fig('overview','原图矢量提取概览。红色偏梁、绿色偏墙柱、蓝色偏轴网；颜色为分析映射。图外参考几何也仍然保留。'))
parts.append('</section><section id="project"><h2>二、项目内容与可恢复的楼层体系</h2><p>图签显示项目为<strong>仁寿县普惠型养老项目（一期）／1#楼</strong>，设计号 <code>HT2026-090</code>，样本图签日期为 <code>2026.09</code>、版本为“第一版”。文件修改时间为 2026-11-25。图签日期与文件时间不能证明它是最终有效施工版本，正式建模前需要冻结版本来源。</p>')
parts.append(table(['图纸组','图签数量','可用于什么'],[
['基础平面布置图',1,'独立基础、条形基础、局部基顶标高、抗水板及基础说明'],
['竖向构件平面布置图',4,'基顶至一层、一层至四层、四层至五层、五层至屋面的墙柱定位'],
['竖向构件配筋详图',4,'异形截面、编号和尺寸校核；后续钢筋语义来源'],
['结构平面布置图',5,'一层、二层、三四层共用、五层、屋面：梁板定位、板厚、洞口与局部标高'],
['楼板配筋图',5,'板区和构造信息交叉核对；不能与结构平面重复建实体'],
['梁平法施工图',5,'梁编号、截面、跨数、集中与原位标注'],
['墙身大样',2,'墙身、洞口及构造细节参考'],
['LT-1 / LT-2 楼梯大样',2,'平面、剖面、平台和梯段；应单独处理'],
['合计',28,'按图签识别，不是 28 个楼层']]))
parts.append('<p>层高表块 <code>FT-1563477328</code> 在多张图重复引用。以下是本次读出的<strong>候选楼层基准</strong>，尚未形成完整构件—楼层对应表。</p>')
parts.append(table(['层 / 参照','相对结构标高（m）','建模含义与证据'],[
['地下室 / 默认基顶','默认 -4.550；多处局部更低','基础说明句柄 9D75；表中地下室层高 4.500。局部基顶不得用默认值覆盖'],
['一层','-0.050','层高表 3D0；相邻上层高差 3.600'],
['二层','3.550','3D3'],['三层','7.150','3D6'],['四层','10.750','3EA'],['五层','14.350','3E5'],['屋面','17.950','407；屋面与下层高差 3.600'],
['绝对高程基准','±0.000 = 406.600 m','基础说明 9D75；如统一使用该基准，绝对 405.300 对应相对 -1.300 m，适用区域须核对']]))
parts.append('''<p>一层主轴网总尺寸实测标注为 <strong>58,400 × 27,200 mm</strong>。横向总长在原生尺寸对象 <code>C8FF/C9B9</code> 中测得 58,400，文字无覆盖。该尺寸是轴网范围，不是建筑面积。平面有凹缺和局部变化，不能直接以矩形面积乘楼层数计算工程量。</p>
<p>可读取 C30/C35 材料分区、梁截面（例如 <code>KL1(1) 200x600</code>、<code>LL5(1) 200x400</code>）、一层未注明板厚 130 mm、屋面未注明板厚 120 mm，以及局部 h=100/120/250。层高表材料栏按构件类别划分，不能给整栋统一赋同一个混凝土等级。配筋中的 <code>%%132/%%133</code>、私有字形需保留原码并单独解释。</p>''')
parts.append(fig('first-floor','一层结构图的矢量重绘。原生几何保留；文字为替代字体、近似排版，钢筋字形可能显示原始编码，不作为正式出图。'))
parts.append('</section><section id="risk"><h2>三、最影响自动建模的七个问题</h2>')
parts.append(table(['问题','本图实证','实现上必须怎么做'],[
['图纸分区与跨图对齐','28 图签散放在一个模型空间；同一轴网反复插入','按图框/图名建立 sheet_id，求每张图到统一建筑坐标的变换。不能直接使用排版坐标建模型'],
['旧块名与当前图名不一致','块名含六层、4.500~18.900；图名和层高表为一至五层、屋面17.950','以现行图签、层高表及图内内容交叉确认。块名仅为线索；报告为命名不一致，未认定设计错误'],
['多图重复同一实体','轴网块20次引用，层高表19次引用；同层结构、梁、板图共享底图','几何主来源与属性补充来源分开；梁可按跨拆分，但保留原梁编号的母子关系，避免三倍计数'],
['绝对/相对/局部标高并存','一层局部标注H=405.300，图例与板区对应；基础有-5.100/-5.200/-5.400/-5.900/-6.300','按图例和区域赋值；这可能是合法错层，不能当作错误统一修正。梁顶、梁底、轴线标高分别存储'],
['基础与地下室范围混杂','基础图反复出现“详地下室”；存在4#相关块与图外几何','限定1#范围；相关地下室完整图未提供的部位记录缺口。不能将所有矩形都识别为本楼独立基础'],
['构造差异与局部优先级','叠合板/现浇板、不同板厚、异形墙柱、楼梯、洞口；有局部抗震构造措施三级文字','先确定几何；保存类型与原文属性。局部标注优先级需复核，不能机械套用全局默认'],
['阻尼器与分析条件','1C4E/1C4F/1C50说明了阻尼器所在楼层区间','几何模型可先登记待核位置。力学模型还需阻尼器型号、参数、连接、荷载与边界条件']]))
parts.append('<p><strong>资料缺口：</strong>28 张图签中未找到独立的“结构设计总说明”图签，多处附注却引用该说明；另有“详建施”“详地下室”等引用。因此“无外参缺失”不能推导为“设计资料完整”。正式范围还需核对建筑平剖面、地下室关联图、总说明、变更及阻尼器资料。对构件数量、体积、识别准确率和自动完成率，本次均不作虚构统计。</p>')
parts.append(fig('foundation','基础局部证据：多种基顶标高、基础编号和“详地下室”引用。'))
parts.append('</section><section id="github"><h2>四、本地项目与 GitHub 实现经验</h2><p>检索与查验日期：2026-12-01。下面区分源码能力、作者演示与本机实测；未在这份楼图上运行第三方建模项目。公开仓库的存在、星数或测试文件，均不代表已适配本图。</p>')
rows=[
['本地 '+link(repo('ISA-AnXiaoYan/CadTranslate2025','docs/HEADLESS.md'),'CadTranslate2025'),'已读本地源码及文档；本地 HEAD c7abcd6，工作树干净，远端同提交。原方案是 AutoCAD 2025/.NET 8，当前机器为2020。','借用副本隔离、句柄追溯、哈希、原生提取和读回核验方法；现有项目不识别结构构件。此次另编2020兼容只读提取器。','MIT；可直接继承工作方法，扫描接口须适配版本'],
['基础库 '+link(repo('mozman/ezdxf'),'ezdxf')+' / '+link(repo('IfcOpenShell/IfcOpenShell'),'IfcOpenShell'),'ezdxf负责DXF实体；IfcOpenShell负责IFC语义与几何API。此次已实测ezdxf读取本图导出的DXF；未安装或验证IFC建模输出。','将提取、结构语义、模型生成分层；统一单位，导出后重开并校验几何、类型、层级与属性。','MIT / LGPL-3.0；推荐作为核心基础设施，锁定经验证的版本'],
['国内图层经验 '+link(repo('SBESIRC/ThMEPEngine'),'ThMEPEngine'),'查看梁柱识别源码：图层筛选、空间索引、轮廓合并、双线梁识别；柱填充匹配规则要求S_COLU_HACH等特定命名。','借鉴“图层→候选→几何合并→语义”链。当前图有COLU_HATCH等命名，不能原样套其规则。ThIfc类名本身不证明完成IFC交付。','仓库元数据无许可证；依赖较多，适合作思路参考，不默认可复制分发'],
['Revit柱专项 '+link(repo('PhanCongVuDuc/Sonny','docs/features/ColumnFromCad.md'),'Sonny / ColumnFromCad'),'有源码和集成测试：测试样本预期37矩形柱+8圆柱，共45柱；须用户选图层、族、基底/顶部标高。这里只核查了测试定义，未运行Revit。','可借鉴真实族实例、尺寸匹配、旋转和单位转换。源码对单柱失败有静默跳过，复用时需显式保留失败清单。无法包办墙梁板及异形截面。','MIT；若选原生RVT，值得做单构件原型'],
['CAD建筑拓扑 '+link(repo('OdedCas/mytools-pyrevit','README.md'),'mytools-pyrevit'),'源码目录含图层分类、双线墙合并、端点吸附和识别测试。README侧重单房间/公寓，部分多房间功能仍在路线图。','借鉴调试快照与容差管理；默认补墙、默认厚度和开口推断不宜直接用于结构模型。','元数据未识别许可证；只作算法参考，不能当完整结构引擎'],
['AI语义与导出分离 '+link(repo('alvin528/CAD2BIM','README.md'),'CAD2BIM'),'导出器读取明确model-spec，不直接识别DWG；源码允许IfcBeam/IfcColumn。可复现样例为显式公寓规格；公开图纸到规格全流程、跨楼层基准仍列为待办。','采用“证据→显式规格→确定性导出→对照复核”的组织方式；AI用于文字解释与候选，不让它自由猜测构件尺寸。','LICENSE为Apache-2.0（元数据是NOASSERTION）；可借鉴协议，非现成自动识图产品'],
['学习型基础识别 '+link(repo('Roseglyph/struct2bim','README.md'),'Struct2BIM'),'聚焦基础、柱和系梁；有合成场景、DXF/IFC导出及数据验证。作者说明未附训练权重、未公布检测指标。','适合以后多项目批量识别时研究合成数据与校准；“同一场景生成图纸与IFC”不能证明真实图纸反向恢复。','Apache-2.0；本楼首轮不建议投入训练'],
['宣传核验样例 '+link('https://github.com/nasserelgabry/Gabry-Extension','Gabry-Extension'),'README声称有ColumnsFromCAD等49+脚本；此次默认分支树仅看到说明、安装器和许可证等6个文件，没有所述脚本目录。','不把README功能表计为可复用源码；进一步评估需拿到实际发布包并单独审查。','暂不列入实施依赖']]
parts.append(table(['项目','实际看到了什么','对本项目的经验','许可 / 采用建议'],rows))
parts.append('<p>附：'+link('https://github.com/JWock82/Pynite','PyNite')+' 属于有限元求解器，不是施工图识别器。其存在不能填补本项目的荷载、支座、节点连接、阻尼器与设计依据。未来若目标是计算，应另确定求解软件和专业校核责任。</p>')
parts.append('<p>源码入口：'+link(repo('SBESIRC/ThMEPEngine','App/ThMEPEngineCore/Engine/ThRawBeamRecognitionEngine.cs'),'梁识别')+' · '+link(repo('SBESIRC/ThMEPEngine','App/ThMEPEngineCore/Service/ThStructureColumnLayerManager.cs'),'柱图层规则')+' · '+link(repo('PhanCongVuDuc/Sonny','source/Sonny.Application.UseCases/ColumnFromCad/Implements/ColumnFromCadInteractor.cs'),'柱创建与异常处理')+' · '+link(repo('alvin528/CAD2BIM','.agents/skills/cad2bim/cad2bim_runtime/exporter.py'),'显式规格导出器')+'。这些链接按本次查到的提交固定。</p>')
parts.append('</section><section id="route"><h2>五、可行路线比较</h2>')
parts.append(table(['路线','主要成果','本图适配与代价','建议'],[
['A. AutoCAD原生读取 + 矢量规则 + 人工复核 + IFC生成','IFC结构BIM、GLB预览、构件与证据JSON','最大限度使用现有图层/标注；需定制跨图对应、梁标注关联和板区闭合。无需先配Revit环境。','首选；先在代表性范围试点'],
['B. 相同识别前端 + Revit API / pyRevit建原生构件','可编辑RVT、族类型、楼层、明细表，另导出IFC','识图难度与A相同；额外需要Revit版本、授权、族库与模板；当前只查到AutoCAD安装，未验证Revit可用。','若后续团队必须用RVT编辑，第一期就选此输出后端'],
['C. 天正原始对象 / 原设计软件数据优先','可能直接读取部分墙柱属性或更高层模型数据','原DWG有代理对象；必须有匹配对象解释器或原软件导出能力。可恢复程度目前未知。','有原设计模型、计算模型或接口时优先小样验证；不要因等待它阻止A试点'],
['D. 纯图片/VLM/检测网络驱动','候选构件、几何模型','现图已有精确矢量，栅格化反而丢坐标与句柄；仍需标定、训练/提示设计和逐项复核。','仅辅助复杂说明与弱图层区域，不作为第一条主线'],
['E. 半自动辅助人工建模','由BIM人员建立的RVT/IFC','一次性项目可能更省总成本；可自动做楼层、族尺寸、批量放置和复核，不必先做通用识图系统。','若仅需这一栋且交期优先，可与A的小样工时进行比较']]))
parts.append('''<div class="flow"><div>DWG 副本<br><small>原生对象 + 原文 + 句柄</small></div><b>→</b><div>分图与坐标统一<br><small>轴网 / 楼层 / 标高区域</small></div><b>→</b><div>构件候选与复核<br><small>截面 / 连通 / 来源 / 待核</small></div><b>→</b><div>确定性生成<br><small>IFC 或原生 Revit</small></div><b>→</b><div>读回与对照<br><small>三维 + 平面投影 + 差异表</small></div></div>
<p>AI最适合解释附注、整理截面和指出冲突；坐标变换、尺寸计算、实体生成及数量核对使用确定性程序。任何默认值必须写入记录，未知不伪装成“已识别”。</p>''')
parts.append('</section><section id="output"><h2>六、建议明确到文件和内容的建模成果</h2><p><strong>建议首期目标：</strong>结构几何 + BIM 语义 + 可追溯证据。以地下室/基顶、1–5层和屋面为候选层级，覆盖已核准范围内的梁、柱、结构墙、楼板/洞口、独立/条形基础；楼梯作为单独验收项。未定位的阻尼器和外部地下室构件先列为待核，不凭说明猜位置。</p>')
parts.append(table(['成果','具体包含','不能据此声称'],[
['model.ifc','楼层、IfcBeam/Column/Wall/Slab/Footing等类别；真实尺度、截面与标高；材料来源及来源标识','可打开IFC不代表几何正确、构件齐全或工程合格'],
['model.glb + 查看器','按楼层/类别显隐、选择、高亮待核项、剖切；属性通过构件ID与清单关联','单独GLB不保留完整BIM语义，也不直接适合结构计算'],
['model-spec.json / 构件清单','构件唯一ID、类型、楼层、定位、截面、顶底标高、材质、原图文件哈希/句柄/块路径、证据、推断与复核状态','CAD实体数、文本数和块数不是物理构件数'],
['逐层平面对照图 + 问题清单','模型投影与原图叠加；漏项、重复、偏移、尺寸差异和未决标高','好看的透视图不能替代平面、剖面及标高核对'],
['model.rvt（选配）','通过Revit API建立原生梁、柱、墙、板等；族参数与楼层约束可编辑','将IFC导入Revit不保证得到同等可编辑的原生族和约束'],
['工程量汇总（模型核验后）','分层、分类尺寸与几何体积；明确净量/毛量及梁板交叠扣减规则','不能直接作为结算清单或钢筋下料量'],
['分析模型（后续独立目标）','杆/壳、节点连通、偏心、支座、材料本构、荷载工况与阻尼器定义','几何BIM并不自动等于可计算、可审查的结构分析模型'],
['钢筋深化（后续独立目标）','在语义和构造复核后才生成锚固、搭接、箍筋区、钢筋形状与清单','平法文字可读不等于已恢复全部钢筋与施工做法']]))
parts.append('<p>推荐以 IFC4 为首个交换目标，但应由最终接收软件做样本兼容验收。原生参数化族属于另一个交付标准。Autodesk '+link('https://help.autodesk.com/cloudhelp/2024/ESP/Revit-API/files/Revit_API_Developers_Guide/Revit_Geometric_Elements/Revit_API_Revit_Geometric_Elements_DirectShape_html.html','DirectShape 文档')+'明确说明，外部格式可能以几何形状导入而非完整原生构件；IfcOpenShell '+link('https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/geometry/add_profile_representation/index.html','截面拉伸 API')+'和'+link('https://docs.ifcopenshell.org/autoapi/ifcopenshell/validate/index.html','校验 API')+'可支持生成与格式校验，语义正确性仍需另查。</p>')
parts.append('</section><section id="pilot"><h2>七、先用可验收试点决定是否扩展</h2><p>不建议从最复杂的完整基础图开始。推荐采用<strong>二层或三/四层共用平面的一段完整轴网区域</strong>作为主样本，另加一层错层区、基础局部和一个楼梯段作挑战样本。这样既能验证主流程，也不会因只选规则矩形而高估自动化能力。</p>')
parts.append(table(['阶段','应拿到的结果','建议投入 / 继续条件'],[
['P0 资料与对应关系确认','28张图的目录与范围、楼层表、轴网变换、材料/标高优先级、明确缺图表','约1–2人日；先解决版本、1#与地下室范围及局部标高'],
['P1 代表区试点','建议覆盖约20条梁跨、10个墙柱候选、8个板区、2种基础及1个梯段；实际数量由选区决定','约2–4人日；这些是测试覆盖建议，不是从本图统计出的数量'],
['P2 扩展整栋几何BIM','逐层构件、待核项、IFC/GLB及平面对照','试点通过后粗估5–12人日；异常多或资料缺失则重新估算'],
['P3 原生Revit后端（需要时）','族库映射、参数约束、RVT保存读回、明细表','在可用Revit/模板基础上另约3–8人日；异形族与版本差异可能增加'],
['钢筋与分析模型','独立输入、专业校核和验收计划','本次资料不足以可靠估工，不合并进前述范围']]))
parts.append('<p class="note">上述为单名熟悉CAD/BIM开发人员的工作量判断，非报价、非承诺；不含等待补图、软件采购与设计人员确认。一次性人工BIM建模是否更划算，应以P1测得的实际纠错工时比较。当前没有本图自动建模准确率或完成率实测数据。</p>')
parts.append(table(['试点验收项','建议判定办法'],[
['单位与坐标','毫米→米仅转换一次；逐张图验证不少于3个非共线轴网交点；保留source_to_model_transform'],
['几何准确','先约定5mm作为普通矢量构件定位/尺寸的开发验收初值；不是施工允许误差。精确尺寸标注应能逐项复现；特殊部位单独定规则'],
['楼层和标高','层基准数值一致；梁顶/中心/底、板面/板底及局部高差分别核对，禁止按统一层高盲目拉伸'],
['覆盖与误识别','由人工核准样本形成真值；分别计算各类构件precision/recall。试点交付必须能解释每个样本的建模/排除/待核状态，不先许诺95%或100%自动识别'],
['连通与重复','检查梁端与支承关系、墙柱跨层连续、板洞及相邻边界；同层多图不得生成重复实体；区分设计分缝与错误断开'],
['失败可见','输入候选数 = 成功数 + 明确排除数 + 失败/待核数；不能只报告“创建了多少个”而吞掉失败'],
['文件与追溯','IFC独立重开、类型/楼层/属性检查、几何生成检查；抽样每个模型对象能定位回源文件与句柄/块路径'],
['复用价值','记录每100个构件的人工修正耗时、需要修改的规则数、对另一楼层的迁移结果；据此决定全楼和多项目投入']]))
parts.append('</section><section id="decision"><h2>八、供你拍板的选择</h2>')
parts.append(table(['需要确定','我的建议','另一种选择会改变什么'],[
['主要用途','先做结构BIM：看三维、查构件、对照图纸，模型核验后再统计工程量','如果核心目的是受力分析，应先补计算输入与设计依据，不能把看模试点当成分析模型完成'],
['主交付格式','尚无指定接收软件时选IFC + GLB + 构件/证据清单','若团队日常在Revit改模型，选原生RVT + IFC，提前固定Revit版本与族模板'],
['首轮细度','主体混凝土几何、基础、洞口；楼梯单列；配筋先存原文属性','要求全钢筋、节点构造或施工下料将显著扩大范围'],
['先投入多大','先完成P0/P1，对照样本后决定全栋','若只求一次交付且期限短，同时比较半自动辅助人工建模的总工时'],
['需要补充的资料','结构设计总说明、建筑剖面/楼层基准、关联地下室图、变更版本；分析用途另补荷载与阻尼器参数','已有设计软件原生模型或计算模型时，可先验证直接导出是否更省工作']]))
parts.append('<div class="recommend"><strong>推荐决策：</strong>选择路线 A，批准一个“可追溯结构 BIM 小样”，以 IFC + GLB + 证据清单交付；如果明确必须继续在 Revit 内编辑，则将同一识别前端接到路线 B。先用样本证明准确性、覆盖和纠错成本，再扩展全楼。</div></section>')
parts.append('<section id="evidence"><h2>附录：可核对的本地证据</h2><p>工作目录：<code>E:\\00DWG\\analysis-20261201</code>。仅在本地进行图纸提取；GitHub查询使用公开项目关键词，未上传源DWG。</p>')
parts.append(table(['文件','内容'],[
[link('t3-summary.json','t3-summary.json'),'对象类型、图层、代理/外参、块参照汇总'],
[link('original-summary.json','original-summary.json'),'原版对照及原始自定义对象类'],
[link('t3.json','t3.json'),'原生读取完整实体记录：句柄、所属块、图层、文字、坐标和包围盒'],
[link('t3-texts.json','t3-texts.json'),'原生文字证据，保留句柄及块定义坐标'],
[link('flat-texts.json','flat-texts.json'),'展开到模型空间后的文字坐标；虚拟对象没有稳定原生句柄，正式建模须补齐父块路径映射'],
[link('sheets.json','sheets.json'),'28张图签标题与来源句柄'],
[link('github-evidence.json','github-evidence.json'),'公开源码/README查阅快照与查询到的提交号'],
[link('source_hashes_before.json','扫描前哈希')+' / '+link('source_hashes_after.json','扫描后哈希'),'两份源文件逐一匹配'],
[link('tools/Inspect.cs','Inspect.cs')+' / '+link('tools/render.py','render.py'),'本次只读提取和示意重绘脚本；不是正式建模程序']]))
parts.append('''<p class="note">检查边界：完成原生实体与文本普查、图签/标高/尺寸样本核查、4张提取预览和公开项目源码调查。没有逐个恢复全楼构件，也没有执行结构设计复核。预览不渲染全部填充、遮挡及专用字体，字体错位或钢筋编码显示不应被当作源DWG缺陷。</p>''')
parts.append(table(['仓库','本次查询到的提交','提交日期（UTC）'],[[link('https://github.com/'+c['repo'],c['repo']),link('https://github.com/'+c['repo']+'/commit/'+c['sha'],c['sha'][:12]),c['date'][:10]] for c in gh['commits']]))
parts.append('</section><footer>分析依据为本次实际读取与公开来源；建议、推断和未验证事项已分别标识。此报告供路线与交付范围决策。</footer>')
style='''body{margin:0;color:#1d2b3b;background:#f1f4f7;font-family:"Microsoft YaHei","Segoe UI",sans-serif;font-size:16px;line-height:1.8}main{max-width:1280px;margin:0 auto;padding:34px 26px}header{background:#12283d;color:white;padding:44px;border-radius:16px}h1{font-size:36px;line-height:1.35;margin:12px 0}h2{font-size:25px;color:#18394e;margin:0 0 20px}h3{font-size:19px;margin:0 0 12px}p{margin:12px 0}.eyebrow{font-size:14px;color:#aac6d8;letter-spacing:1px}.lead{font-size:19px;color:#dce9f1;max-width:1020px}.badges{display:flex;flex-wrap:wrap;gap:9px;margin-top:24px}.badges span{border:1px solid #55758b;border-radius:20px;padding:3px 12px;font-size:13px}nav{display:flex;flex-wrap:wrap;gap:18px;padding:20px 4px}a{color:#12658d;text-decoration:none}a:hover{text-decoration:underline}section{background:white;margin:0 0 24px;padding:30px;border-radius:12px;border:1px solid #e0e7ec}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:22px}.cards article{padding:21px;background:#f1f6f8;border-top:3px solid #267b8c;border-radius:6px}.table{overflow:auto;margin:18px 0}table{width:100%;border-collapse:collapse;font-size:14px;line-height:1.75}th{background:#e9f0f5;color:#173b52;text-align:left}td,th{padding:13px 15px;border:1px solid #dce4ea;vertical-align:top}tr:nth-child(even)td{background:#fafcfd}td:first-child{min-width:125px}code{font-family:Consolas,"Microsoft YaHei",monospace;background:#edf2f5;border-radius:4px;padding:2px 5px;font-size:.9em;overflow-wrap:anywhere}figure{margin:24px 0 8px}figure img{max-width:100%;border:1px solid #d8e1e6}figcaption{font-size:13px;color:#657585}.flow{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:22px 0}.flow div{background:#e9f3f5;border-radius:7px;padding:13px;flex:1;min-width:120px;text-align:center}.flow small{color:#5a707b}.note{background:#fff6e9;border-left:4px solid #c98b28;padding:15px;color:#6d5430;font-size:14px}.recommend{background:#e4f2ee;color:#184f3c;border-left:5px solid #288469;padding:22px;margin-top:22px}footer{font-size:13px;color:#687986;padding:12px} @media(max-width:760px){main{padding:12px}header,section{padding:22px}h1{font-size:27px}.cards{grid-template-columns:1fr}}@media print{body{background:white}main{max-width:none;padding:0}nav{display:none}header{border-radius:0}section{break-inside:auto}h2{break-after:avoid}tr{break-inside:avoid}a{color:inherit}}'''
doc='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>S-1#楼 DWG自动结构建模综合分析</title><style>'+style+'</style></head><body><main>'+''.join(parts)+'</main></body></html>'
(R/'综合分析与决策建议.html').write_text(doc,encoding='utf-8')
sheets=[{'title':e['text'],'handle':e['handle'],'position':e.get('pos')} for e in ms if e['layer']=='TITLE-TEXT' and e['text']!='1#楼']
(R/'sheets.json').write_text(json.dumps(sheets,ensure_ascii=False,indent=2),encoding='utf-8')
print('REPORT',len(doc),'chars;',len(sheets),'sheets')

import pathlib,json,sys,logging,warnings
sys.stdout.reconfigure(encoding='utf-8',errors='replace');logging.getLogger('ezdxf').setLevel(logging.ERROR);warnings.filterwarnings('ignore')
import ezdxf
from ezdxf.addons.drawing import RenderContext,Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration,ColorPolicy,BackgroundPolicy,LinePolicy,HatchPolicy
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
R=pathlib.Path(__file__).resolve().parents[1];O=R/'offline-output';doc=ezdxf.readfile(O/'P02_二维部分恢复_含缺项.dxf')
for style in doc.styles:style.dxf.font='msyh.ttc';style.dxf.bigfont=''
for layer in ['RECOVERY_MISSING','RECOVERY_NOTES']:doc.layers.get(layer).off()
ctx=RenderContext(doc);font=FontProperties(fname='C:/Windows/Fonts/msyh.ttc');s=json.loads((O/'recovery_summary.json').read_text(encoding='utf-8'))
cfg=Configuration(background_policy=BackgroundPolicy.WHITE,color_policy=ColorPolicy.BLACK,line_policy=LinePolicy.ACCURATE,lineweight_scaling=.45,min_lineweight=.025,hatch_policy=HatchPolicy.SHOW_OUTLINE)
fig=plt.figure(figsize=(22,14),dpi=160);ax=fig.add_axes([.025,.055,.95,.89]);ax.set_aspect('equal');ax.axis('off')
Frontend(ctx,MatplotlibBackend(ax),config=cfg).draw_layout(doc.modelspace(),finalize=True)
ax.set_xlim(257600,366800);ax.set_ylim(9800,78500);ax.axis('off')
fig.text(.025,.97,'P02 一层平面｜离线二维部分恢复（未完成原图对照）',fontproperties=font,fontsize=18,color='#18374a')
fig.text(.025,.015,'实线为原生几何/可唯一恢复的线圆，非墙体定位框；自定义文字为内容重排。缺失项请结合红色标记及清单核查。',fontproperties=font,fontsize=10,color='#526e7e')
fig.savefig(O/'P02_二维部分恢复_预览.png',dpi=180)
for g in s['markers']:
 ax.plot(g['x'],g['y'],marker='x',markersize=3,color='#c73333',mew=.6)
fig.text(.68,.97,'红×：尚有未恢复图形',fontproperties=font,fontsize=12,color='#a8322b')
fig.savefig(O/'P02_二维部分恢复_缺项分布.png',dpi=180)
ax.set_xlim(278000,294000);ax.set_ylim(27500,46500);fig.texts[0].set_text('P02 局部｜墙线与门窗恢复情况（红×为缺项）');fig.savefig(O/'P02_墙门窗局部.png',dpi=200)
plt.close(fig);print('PREVIEWS COMPLETE',flush=True)

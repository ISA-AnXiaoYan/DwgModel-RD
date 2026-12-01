import pathlib,json,sys,logging
sys.stdout.reconfigure(encoding='utf-8',errors='replace');logging.getLogger('ezdxf').setLevel(logging.ERROR)
import ezdxf
from ezdxf.addons.drawing import RenderContext,Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration,ColorPolicy,BackgroundPolicy,LinePolicy
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
R=pathlib.Path(__file__).resolve().parents[1];O=R/'output';doc=ezdxf.readfile(O/'P02_二维恢复_含缺项标记.dxf')
# The preview substitutes one installed font; final DXF retains source styles.
for style in doc.styles:style.dxf.font='msyh.ttc';style.dxf.bigfont=''
for layer in ['RECOVERY_MISSING','RECOVERY_EMPTY','RECOVERY_NOTES']:doc.layers.get(layer).off()
ctx=RenderContext(doc);font=FontProperties(fname='C:/Windows/Fonts/msyh.ttc');summary=json.loads((O/'recovery_summary.json').read_text(encoding='utf-8'))
config=Configuration(background_policy=BackgroundPolicy.WHITE,color_policy=ColorPolicy.BLACK,line_policy=LinePolicy.ACCURATE,lineweight_scaling=.45,min_lineweight=.025)
fig=plt.figure(figsize=(22,14),dpi=180);ax=fig.add_axes([.025,.055,.95,.89]);ax.set_aspect('equal');ax.axis('off')
Frontend(ctx,MatplotlibBackend(ax),config=config).draw_layout(doc.modelspace(),finalize=True)
ax.set_xlim(257600,366800);ax.set_ylim(9800,78500);ax.axis('off')
fig.text(.025,.97,'P02 一层平面｜实际线、弧与文字恢复预览',fontproperties=font,fontsize=18,color='#18374a')
fig.text(.025,.015,'天正原生分解；预览字体替代为微软雅黑。完整缺项见红/橙标记版及缺项清单。原图毫米排版坐标保留。',fontproperties=font,fontsize=10,color='#526e7e')
fig.savefig(O/'P02_恢复预览_清洁版.png',dpi=180)
for g in summary['markers']:
 x,y=g['x'],g['y'];col='#c82222' if g['status']=='无法恢复' else '#bf7d00'
 ax.plot(x,y,marker='o',markersize=4,markerfacecolor='none',markeredgecolor=col,linewidth=.6)
 ax.text(x+170,y+170,g['ids'][0]+('+'+str(len(g['ids'])-1) if len(g['ids'])>1 else ''),fontproperties=font,fontsize=4,color=col)
fig.text(.63,.97,'红 F：未恢复  /  橙 E：空结果待核',fontproperties=font,fontsize=12,color='#a8322b')
fig.savefig(O/'P02_恢复预览_缺项标记.png',dpi=180)
ax.set_xlim(278000,294000);ax.set_ylim(27500,46500);fig.texts[0].set_text('P02 局部放大｜墙线、门扇、开启弧与标注');fig.savefig(O/'P02_墙门窗局部放大.png',dpi=200)
plt.close(fig);print('PREVIEWS COMPLETE')

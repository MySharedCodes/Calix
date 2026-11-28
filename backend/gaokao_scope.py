"""Chinese secondary-school modeling corpus."""
from dataclasses import dataclass
from math import comb, pi, sin, cos, sqrt
import re


@dataclass(frozen=True)
class Family:
    subject: str
    topic: str
    ranges: tuple
    roles: tuple
    code: str
    reference: object
    unit: str
    forms: tuple


def f(subject, topic, ranges, roles, code, reference, train, dev, blind, unit=''):
    return Family(subject, topic, tuple(ranges), tuple(roles.split()), code, reference, unit,
                  tuple(tuple(s.split('|')) for s in (train, dev, blind)))


M, P = '数学', '物理'
FAMILIES = {
    'quadratic_vertex': f(M,'函数',[(2,8),(2,12),(-9,12)],'a b c',
        'First[Maximize[-{a}*x^2+{b}*x+({c}),x]]',lambda a,b,c:c+b*b/(4*a),
        '已知二次函数 f(x)=-{a}x²+{b}x+({c})，求最大值。|求开口向下的抛物线 y=-{a}x²+{b}x+({c}) 的最高点纵坐标。| y=-{a}x²+{b}x+({c}) 的值域上端点是多少？',
        '实数 x 可以任取，-{a}x²+{b}x+({c}) 至多等于多少？',
        '若 y={c}+{b}x-{a}x²，x∈R，y 能取得的最大数是多少？|对任意实数 x 有 -{a}x²+{b}x+({c})≤k，求最小的 k。'),
    'cubic_tangent': f(M,'导数',[(1,6),(-6,5),(-3,3)],'a b x0',
        'ReplaceAll[D[{a}*x^3+({b})*x,x],x->({x0})]',lambda a,b,x0:3*a*x0*x0+b,
        '设 f(x)={a}x³+({b})x，求 x={x0} 处的切线斜率。|求曲线 y={a}x³+({b})x 在横坐标为 {x0} 的点的切线斜率。|给定 f(x)={a}x³+({b})x，计算 f′({x0})。',
        '切点的横坐标为 {x0}，曲线方程 y={a}x³+({b})x，问切线斜率。',
        '对函数 f(x)=({b})x+{a}x³，求导函数在 x={x0} 处的值。|在 y={a}x³+({b})x 上取横坐标 {x0} 的一点，经过该点的切线的倾斜程度用斜率表示，求其值。'),
    'arithmetic_sum': f(M,'数列',[(1,18),(-6,10),(6,22)],'a d n',
        'Sum[{a}+(k-1)*({d}),{{k,1,{n}}}]',lambda a,d,n:n*(2*a+(n-1)*d)/2,
        '等差数列首项为 {a}，公差为 {d}，求前 {n} 项和。|等差数列的首项 a₁={a}，d={d}，求 S_{n}。|把以 {a} 起始、每项递增量为 {d} 的等差数列的前 {n} 项相加。',
        '等差数列前 {n} 项的和是多少？第一项 {a}，相邻两项后项减前项是 {d}。',
        '把等差数列的第1至第 {n} 项全部加起来；数列满足 a₁={a}，aₖ₊₁−aₖ={d}。|一串数的开头是 {a}，每到下一项加 {d}；求从开头数 {n} 项的合计。'),
    'geometric_term': f(M,'数列',[(1,10),(2,4),(4,9)],'a q n',
        '{a}*{q}^({n}-1)',lambda a,q,n:a*q**(n-1),
        '等比数列首项 {a}，公比 {q}，求第 {n} 项。|a₁={a}，且等比数列的公比为 {q}，a_{n} 是多少？|每一项都是上一项的 {q} 倍，从 {a} 开始，求序号 {n} 的项。',
        '从第1项 {a} 开始，相邻两项的后项除以前项恒为 {q}，写出第 {n} 项。',
        '在等比数列中，a₁={a}，aₖ₊₁/aₖ={q}，求 a_{n}。|首项取 {a}；逐次乘 {q} 得到一列数。把首项计为第1项，问第 {n} 个数。'),
    'geometric_sum': f(M,'数列',[(1,10),(2,4),(4,9)],'a q n',
        'Sum[{a}*{q}^(k-1),{{k,1,{n}}}]',lambda a,q,n:a*(q**n-1)/(q-1),
        '等比数列首项 {a}，公比 {q}，求前 {n} 项和。|a₁={a}，且等比数列的公比为 {q}，S_{n} 是多少？|每一项都是上一项的 {q} 倍，从 {a} 开始，求前 {n} 项的总和。',
        '从第1项 {a} 开始，相邻两项的后项除以前项恒为 {q}，把前 {n} 项相加。',
        '在等比数列中，a₁={a}，aₖ₊₁/aₖ={q}，求 S_{n}。|首项取 {a}；逐次乘 {q} 得到一列数。把首项计为第1项，问截至第 {n} 个数的累加值。'),
    'triangle_side': f(M,'三角',[(3,13),(4,15),(25,135)],'a b angle',
        'Sqrt[{a}^2+{b}^2-2*{a}*{b}*Cos[{angle}*Pi/180]]',lambda a,b,c:sqrt(a*a+b*b-2*a*b*cos(c*pi/180)),
        '三角形两边长分别为 {a}、{b}，夹角为 {angle}°，求第三边。|若 AB={a}，AC={b}，∠BAC={angle}°，求 BC 的长。|已知夹角 {angle} 度，两条相邻边为 {a} 和 {b}，求对边。',
        'A 处的内角为 {angle}°，从 A 出发的两边分别长 {a} 和 {b}，求不经过 A 的边长。',
        '给定 ∠B={angle}°、BA={a} 及 BC={b}，求线段 AC。|两条长度分别为 {a}、{b} 的线段从同一点以 {angle} 度张开，两个自由端相距多少？'),
    'circle_chord': f(M,'解析几何',[(12,25),(2,10)],'radius distance',
        '2*Sqrt[{radius}^2-{distance}^2]',lambda r,d:2*sqrt(r*r-d*d),
        '圆半径为 {radius}，弦到圆心的距离为 {distance}，求弦长。|已知圆的半径 {radius}，一条直线离圆心 {distance}，求该直线在圆内截出的线段长度。|一条弦的弦心距为 {distance}，圆半径 {radius}，弦长为多少？',
        '圆心到割线的垂距是 {distance}，该圆半径为 {radius}，两交点之间相距多少？',
        '把半径 {radius} 的圆纸片沿直线剪开，裁线离圆心 {distance}，求裁口长度。|一条弦的中点与圆心连线长 {distance}，弦的两端都在半径 {radius} 的圆上，求此弦全长。'),
    'ellipse_e': f(M,'解析几何',[(9,25),(2,8)],'a b',
        'Sqrt[{a}^2-{b}^2]/{a}',lambda a,b:sqrt(1-(b/a)**2),
        '椭圆的长半轴 {a}，短半轴 {b}，求离心率。|标准椭圆的 a={a}、b={b}，计算 e。|椭圆短半轴为 {b}，长半轴为 {a}，离心率为多少？',
        '已知一椭圆短半轴长 {b} 且长半轴长 {a}，求两焦点间距与长轴长度之比。',
        '某椭圆的半长轴为 {a}、半短轴为 {b}，写出它的离心率。|设椭圆有长半轴 {a}，短半轴 {b}，求从中心到焦点的距离除以中心到长轴顶点的距离。'),
    'parabola_distance': f(M,'解析几何',[(1,8),(9,15)],'p x0',
        '{x0}+{p}',lambda p,x0:x0+p,
        '抛物线的焦点为 F({p},0)，顶点是原点，开口向右。P 在曲线上且横坐标 {x0}，求 PF。|开口向右且顶点在原点的抛物线，准线 x=-{p}；抛物线上一点的横坐标为 {x0}，求点到焦点的距离。|设抛物线 y²=4×{p}×x，曲线上一点横坐标为 {x0}，求它到焦点的距离。',
        '右开口抛物线的准线是 x=-{p}，x={x0} 的竖直线与抛物线相交，求任一交点至焦点的距离。',
        '在 y²=4·{p}·x 上取横坐标 {x0} 的点 Q，求 Q 到该抛物线焦点的距离。|右开口抛物线顶点在 O，焦点的横坐标是 {p}，动点 M 的横坐标为 {x0} 时，求 MF。'),
    'box_diagonal': f(M,'立体几何',[(2,12),(2,12),(2,12)],'length width height',
        'Sqrt[{length}^2+{width}^2+{height}^2]',lambda a,b,c:sqrt(a*a+b*b+c*c),
        '长方体长 {length}、宽 {width}、高 {height}，求体对角线。|长宽高分别是 {length}、{width}、{height} 的长方体，求相对顶点之间的距离。|底面边长为 {length} 和 {width}、侧棱为 {height} 的直四棱柱，底面是矩形，求空间对角线长。',
        '矩形底为 {length}×{width}，竖直棱长 {height}，问这个长方体两个相对角之间的直线距离。',
        '一个长 {length}、宽 {width}、高 {height} 的矩形盒中能放入的直杆最长是多少？|矩形地面两边分别长 {length}、{width}，天花板高 {height}。地面一角到对面顶角的直线距离是多少？'),
    'binomial_exact': f(M,'概率统计',[(5,12),(2,8),(1,4)],'n p k',
        'Binomial[{n},{k}]*({p}/10)^{k}*(1-{p}/10)^({n}-{k})',lambda n,p,k:comb(n,k)*(p/10)**k*(1-p/10)**(n-k),
        '做 {n} 次独立重复试验，单次成功概率 {p}/10，恰好成功 {k} 次的概率是多少？|每次命中率为 {p}/10，独立射击 {n} 次，求命中次数恰为 {k} 的概率。|一枚偏骰每次出现红面的概率为 {p}/10，独立投 {n} 回，求恰有 {k} 回是红面。',
        '要恰好有 {k} 次成功。已知进行了 {n} 次相互独立的试验，每次成功率 {p}/10，求这一事件的概率。',
        '某选择在每轮抽签中以 {p}/10 的概率出现；各轮独立，共抽 {n} 轮，有且只有 {k} 轮抽中它的概率是多少？|成功率 {p}/10 的试验一连做 {n} 回，互不影响。把成功次数记为 X，计算 P(X={k})。'),
    'hypergeometric': f(M,'概率统计',[(5,13),(5,13),(2,5)],'red blue n',
        'Binomial[{red},{n}]/Binomial[{red}+{blue},{n}]',lambda r,b,n:comb(r,n)/comb(r+b,n),
        '袋中有 {red} 个红球和 {blue} 个蓝球，不放回抽 {n} 个，求全为红球的概率。|盒里 {red} 枚红筹码、{blue} 枚蓝筹码，等可能地一次抽出 {n} 枚，全红概率是多少？|一共有 {blue} 个蓝球和 {red} 个红球，同时等可能地选出 {n} 个，问全红的概率。',
        '每次取出后不放回，抽 {n} 件。起初盒里有 {red} 件红色、{blue} 件蓝色，问不出现蓝色的概率。',
        '从含 {blue} 个蓝球、{red} 个红球的袋中等可能地选出 {n} 个不同的球，求蓝球一个都没选到的概率。|一个箱子有 {red} 张红卡和 {blue} 张蓝卡，无放回抽取 {n} 张，抽出的卡片颜色全是红色的概率为多少？'),
    'complex_norm': f(M,'复数',[(1,12),(1,12)],'real imag',
        'Abs[{real}-{imag}*I]',lambda a,b:sqrt(a*a+b*b),
        '设复数 z={real}-{imag}i，求它的模。|计算 {real}-{imag}i 的模。|在复平面中，z 的实部为 {real}、虚部为 -{imag}，求模长。',
        '复数的虚部为 -{imag}，实部为 {real}，求它的模。',
        '求复数 {real}-{imag}i 所对应的点到原点的距离。|设 z={real}-{imag}i，计算 z 与其共轭之积的非负平方根。'),
    'vector_dot': f(M,'向量',[(1,9),(2,10),(3,12),(2,8)],'ax ay bx by',
        'Dot[{{{ax},{ay}}},{{{bx},-{by}}}]',lambda a,b,c,d:a*c-b*d,
        '平面向量 a=({ax},{ay})、b=({bx},-{by})，求 a·b。|求 ({ax},{ay}) 和 ({bx},-{by}) 的数量积。|向量 u=({ax},{ay}) 和 v=({bx},-{by})，计算点积。',
        '设 v=({bx},-{by})，u=({ax},{ay})，两向量的内积为多少？',
        '如果 A=({ax},{ay})、B=({bx},-{by})，求向量 OA 与 OB 的数量积，O 为坐标原点。|两个平面向量的分量分别是 ({ax},{ay}) 和 ({bx},-{by})，求它们的点乘。'),
    'motion_distance': f(P,'运动学',[(2,13),(1,6),(2,12)],'v a t',
        '({v}*{t}+{a}*{t}^2/2)[m]',lambda v,a,t:v*t+a*t*t/2,
        '物体以 {v} m/s 为初速、沿正方向匀加速运动，加速度 {a} m/s²，求 {t} 秒内的位移。|起始速度 {v} 米/秒，直线上同向的加速度 {a} 米/秒²，求经过 {t} 秒的路程。|小车速度从 {v} m/s 开始，以加速度 {a} m/s² 同向加速，{t} 秒内走多远？',
        '加速度恒为 {a} m/s² 且与初速同向，汽车起初的速度为 {v} m/s，问前 {t} 秒走的距离。',
        '计时起点车速为 {v} m/s，此后车沿直线每秒比上一秒快 {a} m/s。到第 {t} 秒末，它离计时起点多远？|一列车沿正向作匀加速直线运动，加速度 {a} m/s²，计时初速度 {v} m/s。写出 0 至 {t} 秒间的位移。','m'),
    'motion_speed': f(P,'运动学',[(2,13),(1,6),(2,12)],'v a t',
        '({v}+{a}*{t})[m/s]',lambda v,a,t:v+a*t,
        '物体以 {v} m/s 为初速、沿正方向匀加速运动，加速度 {a} m/s²，求 {t} 秒末速度。|起始速度 {v} 米/秒，直线上同向的加速度 {a} 米/秒²，求经过 {t} 秒的速率。|小车速度从 {v} m/s 开始，以加速度 {a} m/s² 同向加速，{t} 秒末速度多大？',
        '加速度恒为 {a} m/s² 且与初速同向，汽车起初的速度为 {v} m/s，问第 {t} 秒末的速度大小。',
        '计时起点车速为 {v} m/s，此后车沿直线每秒比上一秒快 {a} m/s。到第 {t} 秒末，车速是多少？|一列车沿正向作匀加速直线运动，加速度 {a} m/s²，计时初速度 {v} m/s。写出 t={t} s 时的速度。','m/s'),
    'friction_speed': f(P,'动力学与能量',[(2,8),(15,30),(1,4),(2,9)],'m force mu length',
        'Sqrt[2*({force}/{m}-{mu})*{length}][m/s]',lambda m,F,u,x:sqrt(2*(F/m-u)*x),
        '在粗糙水平面上，质量 {m} kg 的物块由静止受水平拉力 {force} N，动摩擦因数 {mu}/10，g=10 m/s²，拉过 {length} m，求末速。|一小箱质量 {m} kg，水平拉力 {force} N、动摩擦因数 {mu}/10，g 取 10 m/s²。最大静摩擦可忽略，箱子起初静止，滑行 {length} m 后有多快？|从静止开始，在水平面上用 {force} N 拉 {m} kg 的物体走 {length} m，动摩擦因数 {mu}/10，重力加速度 10 m/s²，求末速度大小。',
        '水平方向始终施加 {force} N，物体质量 {m} kg，面间滑动摩擦系数 {mu}/10，g=10 m/s²。从静止起滑 {length} m 之后的速率是多少？',
        '质量 {m} kg 的箱子从静止开始在水平地上滑动，牵引力水平且为 {force} N。摩擦因数为 {mu}/10（动摩擦），取 g=10 m/s²。箱子前进 {length} m 时，速度有多大？|一物体初始静止，沿水平粗糙桌面被拉动 {length} m。拉力 {force} N，物体重力对应质量 {m} kg，动摩擦因数 {mu}/10，g=10 m/s²，求拉动后的速率。','m/s'),
    'sticky': f(P,'动量',[(2,9),(3,14),(2,9)],'m u other',
        '({m}*{u}/({m}+{other}))[m/s]',lambda m,u,n:m*u/(m+n),
        '质量 {m} kg 的小车以 {u} m/s 撞上静止的 {other} kg 小车，两车粘住且外界冲量忽略，求碰后速度。|光滑轨道上质量为 {m} kg 的车以 {u} m/s 追上一辆静止的 {other} kg 车，锁在一起，求共同速率。|A 质量 {m} kg，碰前速度 {u} m/s；B 质量 {other} kg 且静止。车在光滑轨道上碰后合体，求速度大小。',
        '在光滑水平面上，静止小车质量 {other} kg，运动小车质量 {m} kg、速率 {u} m/s，相碰后卡住，计算两车的共同速度大小。',
        '直轨上原先停着质量 {other} kg 的车，质量 {m} kg 的来车以 {u} m/s 撞到它后，两车挂钩扣住。水平方向无外界冲量，问扣住后整体的速率。|总外力冲量可忽略：质量 {m} kg 的物体以 {u} m/s 与静止的 {other} kg 物体碰撞，并连成一体，求整体速率。','m/s'),
    'gravity_orbit': f(P,'万有引力',[(4,20),(2,9)],'mu radius',
        '(Sqrt[{mu}/{radius}])[km/s]',lambda mu,r:sqrt(mu/r),
        '卫星绕星球作匀速圆周运动，GM={mu} km³/s²，轨道半径 {radius} km，求线速度。|圆形轨道半径为 {radius} km，中心天体引力参数 GM={mu} km³/s²，求卫星的速率。|只有中心天体引力；设 GM={mu} km³/s²，卫星走半径 {radius} km 的圆，求环绕速度。',
        '天体引力参数等于 {mu} km³/s²，探测器匀速绕行一周的轨道是半径 {radius} km 的圆，求线速度。',
        '假想星体的引力参数 GM 为 {mu} km³/s²，绕它运行的卫星始终与星心相距 {radius} km。已知轨道为圆，问卫星的运行速率。|圆轨道上，探测器到引力中心的距离为 {radius} km，中心天体 GM 取 {mu} km³/s²，计算探测器的线速度。','km/s'),
    'series_current': f(P,'直流电路',[(10,48),(2,18),(3,24)],'v r1 r2',
        '({v}/({r1}+{r2}))[A]',lambda v,r,s:v/(r+s),
        '理想电源 {v} V，两只电阻 {r1} Ω 与 {r2} Ω 串联，求干路电流。|电压 {v} V 加在电阻 {r1} Ω 和 {r2} Ω 的串联组合上，电流多少？|把阻值 {r1} 欧姆、{r2} 欧姆的电阻首尾接成串联支路，端电压 {v} 伏，求电流。',
        '两电阻依次串接，阻值分别是 {r1} Ω 和 {r2} Ω。组合体两端电压为 {v} V，求总电流。',
        '两段电阻线一根接着一根，阻值分别是 {r1} Ω、{r2} Ω，接在 {v} V 的恒压源上，电源输出多少安培？|电源端电压 {v} 伏，从正极依次通过 {r1} 欧姆和 {r2} 欧姆两个电阻再接回负极，算流出正极的电流。','A'),
    'parallel_current': f(P,'直流电路',[(10,48),(2,18),(3,24)],'v r1 r2',
        '({v}*(1/{r1}+1/{r2}))[A]',lambda v,r,s:v/r+v/s,
        '理想电源 {v} V，两只电阻 {r1} Ω 与 {r2} Ω 并联，求干路电流。|电压 {v} V 加在电阻 {r1} Ω 和 {r2} Ω 的并联组合上，总电流多少？|把阻值 {r1} 欧姆、{r2} 欧姆的电阻接成并联支路，端电压 {v} 伏，求总电流。',
        '两电阻并接，阻值分别是 {r1} Ω 和 {r2} Ω。组合体两端电压为 {v} V，求总电流。',
        '两段电阻线各自跨接恒压源的两个端子，阻值分别是 {r1} Ω、{r2} Ω，端电压 {v} V，电源输出多少安培？|电源端电压 {v} 伏，{r1} 欧姆及 {r2} 欧姆的两个电阻各直接接在电源正负极之间，算流出正极的总电流。','A'),
    'magnetic_radius': f(P,'电磁场',[(2,9),(4,25),(1,7),(2,15)],'mass speed charge field',
        '({mass}*{speed}/({charge}*{field}))[m]',lambda m,v,q,B:m*v/(q*B),
        '只受洛伦兹力的粒子质量 {mass} g，速率 {speed} m/s，电荷量绝对值 {charge} mC，垂直进入 {field} T 的匀强磁场，求半径。|在磁感应强度 {field} T 的匀强磁场内，质量 {mass} g、电量大小 {charge} mC 的粒子以 {speed} m/s 垂直于磁场做圆周运动，求轨道半径。|忽略其他力，电荷 {charge} mC 的微粒质量 {mass} 克，入射速率 {speed} m/s，与磁场 {field} T 垂直，洛伦兹轨道半径多少？',
        '圆轨道平面与 {field} T 的磁场垂直。质量 {mass} g、带电荷量大小 {charge} mC 的粒子速率为 {speed} m/s，求该圆的半径。',
        '一带电小球质量 {mass} g，电荷量大小 {charge} mC，初始速度 {speed} m/s 与匀强磁场垂直。场强用磁感应强度 {field} T 表示，只考虑磁力，问它的圆轨道有多大半径。|粒子以 {speed} m/s 在垂直于匀强磁场的平面内回旋，磁感应强度为 {field} T，粒子质量 {mass} g、电量大小 {charge} mC，求回旋半径。','m'),
    'induction': f(P,'电磁感应',[(15,80),(2,9),(1,6),(1,9)],'turns start finish time',
        '({turns}*Abs[{finish}-{start}]/(1000*{time}))[V]',lambda n,a,b,t:n*abs(b-a)/1000/t,
        '线圈有 {turns} 匝，每匝磁通量在 {time} 秒内从 {start} mWb 变到 {finish} mWb，求平均感应电动势大小。|每匝的磁通量初值 {start} mWb、末值 {finish} mWb；线圈 {turns} 匝，耗时 {time} s。求平均感应电动势的绝对值。|求 {turns} 匝线圈的平均感应电压大小：用时 {time} 秒，各匝磁通由 {start} 毫韦伯变至 {finish} 毫韦伯。',
        '磁通由 {start} mWb 变为 {finish} mWb，在该段 {time} 秒内，求 {turns} 匝线圈中平均感应电动势的大小，各匝通量相同。',
        '一只有 {turns} 匝的线圈中，穿过每匝的磁通起初是 {start} 毫韦伯，{time} 秒末为 {finish} 毫韦伯，问这段时间的平均感应电动势的绝对值。|磁通量每匝都是从 {start} mWb 到 {finish} mWb，变化历时 {time} s。量到一个 {turns} 匝线圈两端的平均感应电压，求它的大小。','V'),
    'gas_volume': f(P,'热学',[(2,9),(4,14),(10,21)],'v p final',
        '({v}*{p}/{final})[L]',lambda v,p,q:v*p/q,
        '定量理想气体作等温变化，初体积 {v} L，初压 {p} kPa，末压 {final} kPa，求末体积。|保持温度恒定，密闭气体初始压强为 {p} kPa、体积 {v} 升。压到 {final} kPa 时体积多少？|理想气体恒温压缩，压强由 {p} kPa 变为 {final} kPa，原体积 {v} L，求最终体积。',
        '温度和物质的量都不变，气体初体积 {v} 升，压强从 {p} kPa 改为 {final} kPa，求改变后的体积。',
        '汽缸内只有固定物质的量的理想气体。缓慢移动活塞并始终维持原温度，起初压强 {p} kPa 时占 {v} L，最终读数 {final} kPa 对应体积是多少？|一份理想气体原本占 {v} 升，压强 {p} 千帕。在等温且无泄漏的过程中达到 {final} 千帕，算此时所占体积。','L'),
    'wave_speed': f(P,'振动和波',[(2,16),(3,17)],'wavelength freq',
        '({wavelength}*{freq}/100)[m/s]',lambda l,f:l*f/100,
        '简谐横波的波长为 {wavelength} cm，频率 {freq} Hz，求传播速度。|水面波频率 {freq} Hz，相邻波峰相距 {wavelength} cm，求波速。|机械波每秒振动 {freq} 次，波长 {wavelength} 厘米，求传播速率。',
        '每相隔 {wavelength} cm 的相邻同相点重复出现，波源每秒振动 {freq} 次，求波的速率。',
        '某波源每秒重复振动 {freq} 个周期，沿传播方向两个最近的波峰相距 {wavelength} 厘米，问波峰前进的速率。|连续简谐波的空间重复距离是 {wavelength} cm，时间上每秒重复 {freq} 次。它在介质中传播得多快？','m/s'),
    'double_slit': f(P,'光学',[(410,690),(2,9),(2,8)],'wavelength screen gap',
        '({wavelength}*{screen}/(1000*{gap}))[mm]',lambda l,L,d:l*L/(1000*d),
        '双缝干涉用 {wavelength} nm 单色光，屏到缝 {screen} m，缝距 {gap} mm，求相邻亮纹间距（近轴）。|双缝间隔 {gap} mm，距离屏幕 {screen} m，入射波长 {wavelength} nm，求近轴条纹间距。|同相的两条狭缝相隔 {gap} mm，单色光波长 {wavelength} nm，远屏距离 {screen} m，求中央附近暗纹间距。',
        '近轴双缝实验中，屏距离 {screen} m，两缝间距 {gap} mm，照明波长 {wavelength} nm，问两条相邻明纹的距离。',
        '用波长 {wavelength} 纳米的光照亮一对相距 {gap} 毫米的狭缝。在缝后 {screen} 米放置观察屏，求中央附近相邻条纹的间隔。|屏在双缝之后 {screen} m，缝距为 {gap} mm，单色入射光的波长为 {wavelength} nm；计算条纹中心附近相邻两亮纹的距离。','mm'),
    'photoelectric': f(P,'近代物理',[(5,12),(2,4)],'energy work',
        '({energy}-{work})[eV]',lambda e,w:e-w,
        '能量 {energy} eV 的光子照射逸出功 {work} eV 的金属，求光电子最大初动能。|光电效应实验，金属的逸出功为 {work} eV，光子能量 {energy} eV，最快电子的初动能多少？|单色光中单个光子能量 {energy} eV，电子离开金属至少需 {work} eV，求光电子的最大初动能。',
        '某金属电子的最小逸出能为 {work} eV，吸收 {energy} eV 的一个光子后，逸出电子最大的动能是多少？',
        '入射光一个光子携带 {energy} eV，金属表面释放一个电子最少消耗 {work} eV。求可被打出电子动能的上限。|金属受到单色光照射并发生光电效应；金属逸出功 {work} eV，光子能量 {energy} eV。问最有能量的出射电子的初动能。','eV'),
}


def fill(template, roles, values):
    bindings = {}
    chunks = []
    offset = size = 0
    for match in re.finditer(r'\{([a-z][a-z0-9]*)\}', template):
        literal = template[offset:match.start()]
        role = match[1]
        value = str(values[roles.index(role)])
        chunks += [literal, value]
        size += len(literal)
        if role in bindings:
            raise ValueError(f'repeated quantity role {role}')
        bindings[role] = [size, size+len(value)]
        size += len(value)
        offset = match.end()
    return ''.join(chunks) + template[offset:], bindings


def compile_code(family, values):
    spec = FAMILIES[family]
    if set(values) != set(spec.roles):
        raise ValueError('Missing model quantities')
    # Only decimal-integer spans from the source can be interpolated.
    if any(type(value) is not int or abs(value)>100000 for value in values.values()):
        raise ValueError('Unsupported input value')
    return spec.code.format(**values)


def quantities(text):
    return [(m.start(), m.end()) for m in re.finditer(r'[0-9]+', text)]

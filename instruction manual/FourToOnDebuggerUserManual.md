# 四合一嵌入式调试器使用说明

适用硬件：**JLINKV9-UART-V3.5**。本说明以 2026-11-18 的板型为准，UART／RS485 部分按更换后的版本编写。电脑端操作以 Windows 为例。

## 1. 接口位置

用一根 USB-C 数据线连接电脑，即可使用 J-Link（SWD／JTAG）、UART、RS485 和 CAN。RS485 用于半双工通信，例如 Modbus RTU。CAN 通道用于经典 CAN（CAN 2.0A／2.0B）。

![JLINKV9-UART-V3.5 顶视图，标出 USB-C、拨码、RESET、接线端子和 2×8 排针](./link4-v05-board-top.png)

图中 USB-C 朝上、器件面朝向自己。板子下方的四位端子从左到右为 **RS485 A、RS485 B、CAN L、CAN H**。右侧 2×8 排针用于 SWD／JTAG 和 UART，针脚顺序见下文。配图来自 [2026-11-18 PCB STEP](../3D/3D_PCB_V0.5_2026-11-18.step)。

## 2. 首次连接与驱动

1. 先用支持数据传输的 USB-C 线把 LINK4 接到电脑。
2. 打开 **设备管理器 → 端口（COM 和 LPT）**，确认出现两个串口。若只显示通用名称，可以拔插 LINK4，查看哪两个 COM 口随设备消失和出现。
3. 按下文设置拨码，断电接好目标板，再上电调试。根据用途安装 J-Link 或 CAN 驱动。

### UART／RS485（新版）

UART 和 RS485 **免驱可用**。推荐安装新版的配套驱动，便于设备管理器分别显示 **USB UART** 和 **USB RS485**，选串口时更容易区分。

- [下载 UART／RS485 配套驱动（蓝奏云）](https://wwanp.lanzoul.com/ijwN14fj9rza)
- 提取密码为 **`uart`**

输入密码下载，按驱动包内说明安装。安装后重新插拔设备，再查看端口名称。下图中的 `COM9` 和 `COM10` 是示例，实际使用请以本机显示为准。

![Windows 设备管理器示例，USB RS485 为 COM10，USB UART 为 COM9](./windows-uart-rs485-ports.png)

### J-Link 和 CAN

| 用途 | 驱动或工具 |
|---|---|
| SWD／JTAG 调试 | [SEGGER J-Link Software and Documentation Pack](https://www.segger.com/downloads/jlink/) |
| CAN 收发 | [PEAK-System 驱动](https://peak-system.com.cn/driver/)，按操作系统选择 |

## 3. 拨码与 RESET

| 拨码编号 | ON | OFF |
|---|---|---|
| 1 · LINK-3V3 | J-Link VREF 使用板载 3.3 V | 由目标板给 VREF 提供参考电压 |
| 2 · UART-3V3 | UART Uref 使用板载 3.3 V | 由目标板给 Uref 提供参考电压 |
| 3 · CAN 120R | 接入 CAN 120 Ω 终端电阻 | 断开该终端电阻 |
| 4 · 485 120R | 接入 RS485 120 Ω 终端电阻 | 断开该终端电阻 |

VREF 和 Uref 用于电平参考。使用外部参考电压前，先将对应拨码置 OFF，并确认目标板电平在该硬件版本支持的范围内。避免将外部参考电压与板载 3.3 V 接在一起。

要使用 **RESET** 按键，将排针上的 **nRST** 接到目标板的复位引脚。

## 4. 2×8 排针定义

按板上丝印读表：**器件面朝向自己、USB-C 朝上、排针在右下方**。两排均从左往右读。

| 位置 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| 上排（靠 USB-C） | GD | TCK | TMS | VREF | nRST | TDO | TDI | NC |
| 下排（靠板边） | GD | GD | RXD | TXD | Uref | TRST | 3V3 | 5V |

- **GD** 是 GND。**NC** 留空。
- **RXD／TXD** 对应设备管理器中的 **USB UART**。
- **3V3／5V** 是板载电源输出。用它们给目标板供电前，先核对目标板的供电电压和所需电流，并断开目标板的其他电源。不要将两个输出互接，也不要向输出脚反向供电。

## 5. 常用接线

### SWD／JTAG

| LINK4 | 目标板 |
|---|---|
| TMS | SWDIO |
| TCK | SWCLK |
| GD | GND |
| nRST | RESET（可选，建议接） |
| VREF | 目标板 IO 参考电压（拨码 1 为 OFF 时接） |

3.3 V 目标板可将拨码 1 置 ON，VREF 外部线留空。JTAG 模式改为连接 TCK、TMS、TDI、TDO、GD，复位线按目标板需要连接 nRST 或 TRST。

### UART

LINK4 的 **TXD → 目标 RX**，**RXD → 目标 TX**，**GD → 目标 GND**。3.3 V UART 可将拨码 2 置 ON，并留空外部 Uref。使用其他受支持的 IO 电平时，拨码 2 置 OFF，再接目标板提供的 Uref。串口软件选择 **USB UART** 对应的 COM 口。

### RS485 与 CAN

- **RS485**：A、B 按对端的实际线序连接，串口软件选择 **USB RS485** 对应的 COM 口。两端的波特率、数据位、停止位和校验位应匹配。
- **CAN**：L 接 CANL，H 接 CANH。总线节点使用相同的波特率。
- **总线端接**：本设备位于总线末端且该端尚无终端电阻时，开启对应的拨码 3（CAN）或 4（RS485）。处于总线中间时关闭对应终端。若对端需要信号地参考，可按接线要求从排针的 GD 引出。

## 6. 常见问题

| 现象 | 先检查这些地方 |
|---|---|
| 两个 COM 口都没出现 | 换一根确认能传数据的 USB-C 线，直接接电脑，再查看设备管理器。 |
| 有两个 COM 口，但名称不便区分 | 安装本说明链接中的新版配套驱动，重新拔插后查看名称。 |
| 能打开串口，但收不到数据 | 确认选的是对应通道。UART 检查 TX/RX 交叉、共地和电平，RS485 检查 A/B 线序、通信参数和端接。 |
| J-Link 能识别，但连不上目标 | 确认目标板有电，检查 GD、SWDIO、SWCLK 和 VREF。必要时连接 nRST 并降低调试时钟。 |
| CAN 无报文 | 核对 CANH/CANL、波特率、总线两端的终端电阻，以及总线上是否有其他节点。 |

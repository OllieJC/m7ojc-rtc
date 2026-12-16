# RESOWares RV3032 RTC v0.1 - host connections

Configure the host I²C bus to match the [solder links](../assembly/#configuration).

| Signal | Default | Alternative |
| --- | --- | --- |
| SDA (JP4) | D4 | D6 |
| SCL (JP5) | D5 | D7 |
| INT (JP1) | Open | D2 |

Use 3.3 V with XIAO or Qwiic. Select the [backup supply](../assembly/#configuration) before powering the RTC.

[Schematic](../assembly/native/Schematic.pdf) · [RV-3032-C7 application manual](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf)

#Persistent
Process, Priority, , High

paused := false
pressed_key := ""

; HOTKEYS
F3::ExitApp
F1::
    paused := !paused
    if (paused) {
        SetTimer, PilotLoop, Off
    } else {
        SetTimer, PilotLoop, 5
    }
return

PilotLoop:
if (paused)
    return

FileRead, cmd, pilot.txt
cmd := Trim(cmd)

; Отпустить предыдущую только при смене
if (pressed_key != cmd && pressed_key != "") {
    if (pressed_key = "A")
        Send {a up}
    else if (pressed_key = "D")
        Send {d up}
}

; Зажать новую
if (cmd = "D") {
    Send {d down}
    pressed_key := "D"
} else if (cmd = "A") {
    Send {a down}
    pressed_key := "A"
} else if (cmd = "E") {
    Send {e}
}


; ИНИЦИАЛИЗАЦИЯ
SetTimer, PilotLoop, 5
return
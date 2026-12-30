-- Stays in the Dock while the game runs; quitting it stops the game.
property launcher : ""
property phase : "idle"

on supportFile(fileName)
	return (do shell script "printf %s \"${NP_SUPPORT:-$HOME/Library/Application Support/No Pressure}\"") & "/" & fileName
end supportFile

on startGame()
	set phase to "starting"
	do shell script "rm -f " & quoted form of supportFile("state")
	do shell script quoted form of launcher & " start >/dev/null 2>&1 &"
	display notification "Pierwsze uruchomienie może potrwać kilka minut." with title "No Pressure" subtitle "Uruchamiam grę…"
end startGame

on run
	set projectPath to do shell script "cat " & quoted form of POSIX path of (path to resource "project-path")
	set launcher to projectPath & "/macos/launcher.sh"
	try
		do shell script "test -x " & quoted form of launcher
	on error
		set phase to "idle"
		display alert "Nie znaleziono folderu gry" message "Szukam go tutaj: " & projectPath & return & return & "Jeśli folder został przeniesiony, uruchom w nim ponownie ./macos/install.sh. Jeśli macOS pytał o dostęp do folderu, zezwól na niego." as critical
		quit
		return
	end try
	startGame()
end run

on idle
	if phase is "starting" then
		set current to do shell script "cat " & quoted form of supportFile("state") & " 2>/dev/null || true"
		if current is "ready" then
			set phase to "ready"
			do shell script quoted form of launcher & " open"
		else if current starts with "error:" then
			set phase to "failed"
			activate
			set answer to display alert "Gra się nie uruchomiła" message (text 7 thru -1 of current) as critical buttons {"Zamknij", "Pokaż log", "Spróbuj ponownie"} default button "Spróbuj ponownie"
			if button returned of answer is "Spróbuj ponownie" then
				startGame()
			else
				if button returned of answer is "Pokaż log" then do shell script "open -e " & quoted form of supportFile("start.log")
				quit
			end if
		end if
	end if
	return 1
end idle

-- Clicking the Dock or desktop icon again brings the game back.
on reopen
	if phase is "ready" then do shell script quoted form of launcher & " open"
end reopen

on quit
	if phase is "ready" then
		activate
		try
			display dialog "Zakończyć grę? Otwarte pokoje i wyniki znikną." buttons {"Anuluj", "Zakończ"} default button "Zakończ" cancel button "Anuluj" with title "No Pressure" with icon caution
		on error number -128
			return
		end try
	end if
	if phase is "ready" or phase is "starting" then
		try
			do shell script quoted form of launcher & " stop"
		end try
	end if
	set phase to "idle"
	continue quit
end quit

ScriptName ChampollionTestChild Extends ChampollionTest

; The event is declared in the parent
Function ParentEvents()
	RegisterForCustomEvent(Self, "TestEvent")
	SendCustomEvent("TestEvent")
	UnregisterForCustomEvent(Self, "TestEvent")
EndFunction

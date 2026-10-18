--!strict
-- Client entry point. Everything here is presentation; gameplay lives on the server.

local Effects = require(script.Parent.Effects)
local HUD = require(script.Parent.HUD)
local UpgradeMenu = require(script.Parent.UpgradeMenu)

Effects.init()
HUD.init()
UpgradeMenu.init()

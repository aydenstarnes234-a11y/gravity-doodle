--!strict
-- Server entry point: builds the arena, then starts each gameplay system.

local Systems = script.Parent.Systems

local ArenaBuilder = require(Systems.ArenaBuilder)
local PlayerState = require(Systems.PlayerState)
local Characters = require(Systems.Characters)
local XPService = require(Systems.XPService)
local EnemyService = require(Systems.EnemyService)
local CombatService = require(Systems.CombatService)
local WaveService = require(Systems.WaveService)

ArenaBuilder.build()
PlayerState.init()
XPService.init()
EnemyService.init()
CombatService.init()
WaveService.init()
Characters.init() -- last, so every system is ready before the first character spawns

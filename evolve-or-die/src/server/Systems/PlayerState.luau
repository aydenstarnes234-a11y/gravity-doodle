--!strict
-- Per-player run state: attack stats, XP, level and pending upgrade offers.
-- The server owns all of it. Clients see it through Player attributes and pick upgrades
-- through ChooseUpgrade, which is validated against the offer this module sent.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Progression = require(ReplicatedStorage.Shared.Progression)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Upgrades = require(ReplicatedStorage.Shared.Upgrades)

export type Offer = { id: number, choices: { string } }

export type State = {
	stats: Upgrades.Stats,
	level: number,
	xp: number,
	upgradeCounts: { [string]: number },
	offers: { Offer },
	alive: boolean,
	nextAttackAt: number,
}

local CHOICES_PER_OFFER = 3

local PlayerState = {}

local states: { [Player]: State } = {}
local nextOfferId = 0
local rng = Random.new()
local upgradeOffer: RemoteEvent
local chooseUpgrade: RemoteEvent

local function newStats(): Upgrades.Stats
	return {
		damage = Config.Attack.BaseDamage,
		interval = Config.Attack.BaseInterval,
		splashRadius = Config.Attack.BaseSplashRadius,
		splashRatio = Config.Attack.BaseSplashRatio,
	}
end

local function publish(player: Player, state: State)
	player:SetAttribute("Level", state.level)
	player:SetAttribute("XP", state.xp)
	player:SetAttribute("XPToNext", Progression.xpToNext(state.level))
	player:SetAttribute("Damage", math.floor(state.stats.damage + 0.5))
	player:SetAttribute("AttackInterval", state.stats.interval)
	player:SetAttribute("BlastRadius", state.stats.splashRadius)
	for _, upgrade in Upgrades.List do
		player:SetAttribute(`Upgrade_{upgrade.Id}`, state.upgradeCounts[upgrade.Id] or 0)
	end
end

local function sendCurrentOffer(player: Player, state: State)
	local offer = state.offers[1]
	if offer then
		upgradeOffer:FireClient(player, offer.id, offer.choices)
	else
		upgradeOffer:FireClient(player, nil)
	end
end

local function queueOffer(player: Player, state: State)
	nextOfferId += 1
	table.insert(state.offers, {
		id = nextOfferId,
		choices = Upgrades.rollChoices(CHOICES_PER_OFFER, function(n)
			return rng:NextInteger(1, n)
		end),
	})
	if #state.offers == 1 then
		sendCurrentOffer(player, state)
	end
end

local function onChooseUpgrade(player: Player, offerId: unknown, upgradeId: unknown)
	local state = states[player]
	if not state or typeof(offerId) ~= "number" or typeof(upgradeId) ~= "string" then
		return
	end
	local offer = state.offers[1]
	if not offer or offer.id ~= offerId or not table.find(offer.choices, upgradeId) then
		return
	end
	local upgrade = Upgrades.ById[upgradeId]
	upgrade.apply(state.stats, Config.Attack.MinInterval)
	state.upgradeCounts[upgradeId] = (state.upgradeCounts[upgradeId] or 0) + 1
	table.remove(state.offers, 1)
	publish(player, state)
	sendCurrentOffer(player, state)
end

-- Starts a fresh run: called on join and every respawn.
function PlayerState.reset(player: Player)
	local state: State = {
		stats = newStats(),
		level = 1,
		xp = 0,
		upgradeCounts = {},
		offers = {},
		alive = true,
		nextAttackAt = 0,
	}
	states[player] = state
	player:SetAttribute("RunStart", workspace:GetServerTimeNow())
	publish(player, state)
	sendCurrentOffer(player, state)
end

function PlayerState.get(player: Player): State?
	return states[player]
end

function PlayerState.markDead(player: Player)
	local state = states[player]
	if state then
		state.alive = false
		state.offers = {}
		sendCurrentOffer(player, state)
	end
end

function PlayerState.addXP(player: Player, amount: number)
	local state = states[player]
	if not state or not state.alive then
		return
	end
	local gained
	state.level, state.xp, gained = Progression.addXP(state.level, state.xp, amount)
	for _ = 1, gained do
		queueOffer(player, state)
	end
	publish(player, state)
end

function PlayerState.init()
	upgradeOffer = Remotes.get("UpgradeOffer")
	chooseUpgrade = Remotes.get("ChooseUpgrade")
	chooseUpgrade.OnServerEvent:Connect(onChooseUpgrade)
	Players.PlayerRemoving:Connect(function(player)
		states[player] = nil
	end)
end

return PlayerState

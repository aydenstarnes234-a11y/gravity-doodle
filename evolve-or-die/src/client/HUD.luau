--!strict
-- Heads-up display: survival timer and wave (top), health and XP bars (bottom), a wave
-- banner, and a defeat summary. Driven by attributes and Humanoid events, not per-frame polling.

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")

local UI = require(script.Parent.UI)

local player = Players.LocalPlayer
local C = UI.Colors

local HUD = {}

local function bar(parent: Instance, name: string, position: UDim2, height: number, fill: Color3, back: Color3)
	local frame = UI.new("Frame", {
		Name = name,
		Parent = parent,
		AnchorPoint = Vector2.new(0.5, 0),
		Position = position,
		Size = UDim2.new(1, 0, 0, height),
		BackgroundColor3 = back,
	}, { UI.corner(height // 2), UI.stroke(C.PanelStroke, 1) })
	local fillFrame = UI.new("Frame", {
		Name = "Fill",
		Parent = frame,
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = fill,
	}, { UI.corner(height // 2) })
	local label = UI.new("TextLabel", {
		Name = "Label",
		Parent = frame,
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		FontFace = UI.Font,
		TextColor3 = C.Text,
		TextSize = height - 6,
		TextStrokeTransparency = 0.6,
		Text = "",
		ZIndex = 2,
	})
	return fillFrame, label
end

function HUD.init()
	local gui = UI.new("ScreenGui", {
		Name = "HUD",
		ResetOnSpawn = false,
		IgnoreGuiInset = false,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Parent = player:WaitForChild("PlayerGui"),
	})
	UI.autoScale(gui)

	-- Top center: timer and wave.
	local top = UI.new("Frame", {
		Name = "Top",
		Parent = gui,
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 8),
		Size = UDim2.fromOffset(200, 64),
		BackgroundColor3 = C.Panel,
		BackgroundTransparency = 0.25,
	}, { UI.corner(12), UI.stroke(C.PanelStroke, 1) })
	local timerLabel = UI.new("TextLabel", {
		Parent = top,
		Size = UDim2.new(1, 0, 0, 38),
		Position = UDim2.fromOffset(0, 4),
		BackgroundTransparency = 1,
		FontFace = UI.Font,
		TextSize = 32,
		TextColor3 = C.Text,
		Text = "00:00",
	})
	local waveLabel = UI.new("TextLabel", {
		Parent = top,
		Size = UDim2.new(1, 0, 0, 18),
		Position = UDim2.fromOffset(0, 40),
		BackgroundTransparency = 1,
		FontFace = UI.Font,
		TextSize = 15,
		TextColor3 = C.Fire,
		Text = "WAVE -",
	})

	-- Bottom center: level badge, health bar, XP bar. Sits between the mobile thumbstick and jump button.
	local bottom = UI.new("Frame", {
		Name = "Bottom",
		Parent = gui,
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -14),
		Size = UDim2.fromOffset(380, 64),
		BackgroundTransparency = 1,
	})
	local healthFill, healthLabel = bar(bottom, "Health", UDim2.new(0.5, 0, 0, 14), 24, C.Health, C.HealthBack)
	local xpFill, xpLabel = bar(bottom, "XP", UDim2.new(0.5, 0, 0, 44), 18, C.XP, C.XPBack)
	local levelBadge = UI.new("TextLabel", {
		Name = "Level",
		Parent = bottom,
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(0, -8, 0, 10),
		Size = UDim2.fromOffset(56, 54),
		BackgroundColor3 = C.Panel,
		BackgroundTransparency = 0.15,
		FontFace = UI.Font,
		TextColor3 = C.Text,
		TextSize = 22,
		Text = "1",
	}, { UI.corner(12), UI.stroke(C.Lightning, 2) })
	UI.new("TextLabel", {
		Parent = levelBadge,
		Size = UDim2.new(1, 0, 0, 14),
		Position = UDim2.fromOffset(0, 2),
		BackgroundTransparency = 1,
		FontFace = UI.FontRegular,
		TextColor3 = C.SubText,
		TextSize = 11,
		Text = "LV",
	})

	-- Center banners.
	local banner = UI.new("TextLabel", {
		Name = "Banner",
		Parent = gui,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.28),
		Size = UDim2.fromOffset(500, 60),
		BackgroundTransparency = 1,
		FontFace = UI.Font,
		TextSize = 44,
		TextColor3 = C.Text,
		TextStrokeColor3 = C.Fire,
		TextStrokeTransparency = 0.3,
		TextTransparency = 1,
		Text = "",
	})
	local defeat = UI.new("TextLabel", {
		Name = "Defeat",
		Parent = gui,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.45),
		Size = UDim2.fromOffset(460, 120),
		BackgroundColor3 = C.Panel,
		BackgroundTransparency = 0.15,
		FontFace = UI.Font,
		TextSize = 22,
		TextColor3 = C.Text,
		TextWrapped = true,
		Visible = false,
		Text = "",
	}, { UI.corner(14), UI.stroke(C.Health, 2) })

	local bannerTween: Tween? = nil
	local function showBanner(text: string, color: Color3)
		if bannerTween then
			bannerTween:Cancel()
		end
		banner.Text = text
		banner.TextStrokeColor3 = color
		banner.TextTransparency = 0
		banner.TextStrokeTransparency = 0.3
		local tween = TweenService:Create(
			banner,
			TweenInfo.new(1.2, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, 1),
			{ TextTransparency = 1, TextStrokeTransparency = 1 }
		)
		bannerTween = tween
		tween:Play()
	end

	local function elapsed(): number
		local start = player:GetAttribute("RunStart")
		if typeof(start) ~= "number" then
			return 0
		end
		return workspace:GetServerTimeNow() - start
	end

	-- XP and level.
	local lastLevel = 1
	local function updateXP()
		local level = (player:GetAttribute("Level") :: number?) or 1
		local xp = (player:GetAttribute("XP") :: number?) or 0
		local need = (player:GetAttribute("XPToNext") :: number?) or 1
		levelBadge.Text = tostring(level)
		xpLabel.Text = `{xp} / {need} XP`
		xpFill.Size = UDim2.fromScale(math.clamp(xp / need, 0, 1), 1)
		if level > lastLevel then
			showBanner(`LEVEL {level}`, C.Lightning)
		end
		lastLevel = level
	end
	for _, name in { "Level", "XP", "XPToNext" } do
		player:GetAttributeChangedSignal(name):Connect(updateXP)
	end
	updateXP()

	-- Wave.
	local function updateWave()
		local wave = (workspace:GetAttribute("Wave") :: number?) or 0
		waveLabel.Text = if wave > 0 then `WAVE {wave}` else "GET READY"
		if wave > 0 then
			showBanner(`WAVE {wave}`, C.Fire)
		end
	end
	workspace:GetAttributeChangedSignal("Wave"):Connect(updateWave)
	updateWave()

	-- Health: rebinds to each new character, disconnecting the old one.
	local healthConnections: { RBXScriptConnection } = {}
	local function bindCharacter(character: Model)
		for _, connection in healthConnections do
			connection:Disconnect()
		end
		table.clear(healthConnections)
		defeat.Visible = false
		lastLevel = 1

		local humanoid = character:WaitForChild("Humanoid") :: Humanoid
		local function updateHealth()
			local health = math.max(0, humanoid.Health)
			healthFill.Size = UDim2.fromScale(math.clamp(health / humanoid.MaxHealth, 0, 1), 1)
			healthLabel.Text = `{math.ceil(health)} / {humanoid.MaxHealth}`
		end
		table.insert(healthConnections, humanoid.HealthChanged:Connect(updateHealth))
		table.insert(healthConnections, humanoid:GetPropertyChangedSignal("MaxHealth"):Connect(updateHealth))
		table.insert(healthConnections, humanoid.Died:Connect(function()
			local level = (player:GetAttribute("Level") :: number?) or 1
			defeat.Text = `DEFEATED\nSurvived {UI.formatTime(elapsed())}  ·  Level {level}\nRespawning...`
			defeat.Visible = true
		end))
		updateHealth()
	end
	player.CharacterAdded:Connect(bindCharacter)
	if player.Character then
		task.spawn(bindCharacter, player.Character)
	end

	-- Timer: four updates a second is plenty for a seconds display.
	task.spawn(function()
		while gui.Parent do
			local character = player.Character
			local humanoid = character and character:FindFirstChildOfClass("Humanoid")
			if humanoid and humanoid.Health > 0 then
				timerLabel.Text = UI.formatTime(elapsed())
			end
			task.wait(0.25)
		end
	end)
end

return HUD

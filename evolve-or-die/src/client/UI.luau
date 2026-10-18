--!strict
-- Small helpers and the shared palette for the HUD and menus.

local UI = {}

UI.Colors = {
	Panel = Color3.fromRGB(16, 18, 26),
	PanelStroke = Color3.fromRGB(60, 66, 90),
	Text = Color3.fromRGB(236, 238, 245),
	SubText = Color3.fromRGB(150, 158, 185),
	Health = Color3.fromRGB(255, 92, 70),
	HealthBack = Color3.fromRGB(60, 24, 24),
	XP = Color3.fromRGB(70, 170, 255),
	XPBack = Color3.fromRGB(20, 36, 60),
	Lightning = Color3.fromRGB(70, 170, 255),
	Fire = Color3.fromRGB(255, 130, 40),
}

UI.Font = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Bold)
UI.FontRegular = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Medium)

function UI.new(className: string, props: { [string]: any }, children: { Instance }?): any
	local instance = Instance.new(className)
	for key, value in props do
		if key ~= "Parent" then
			(instance :: any)[key] = value
		end
	end
	if children then
		for _, child in children do
			child.Parent = instance
		end
	end
	if props.Parent then
		instance.Parent = props.Parent
	end
	return instance
end

function UI.corner(radius: number): Instance
	return UI.new("UICorner", { CornerRadius = UDim.new(0, radius) })
end

function UI.stroke(color: Color3, thickness: number): Instance
	return UI.new("UIStroke", {
		Color = color,
		Thickness = thickness,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
	})
end

-- CurrentCamera can briefly be nil while the client starts up.
function UI.camera(): Camera
	while not workspace.CurrentCamera do
		workspace:GetPropertyChangedSignal("CurrentCamera"):Wait()
	end
	return workspace.CurrentCamera :: Camera
end

-- Keeps UI readable from phones to desktops by scaling against a 720p-tall reference.
function UI.autoScale(screenGui: ScreenGui): UIScale
	local scale = UI.new("UIScale", { Parent = screenGui })
	local camera = UI.camera()
	local function update()
		local viewport = camera.ViewportSize
		scale.Scale = math.clamp(math.min(viewport.Y / 720, viewport.X / 1000), 0.6, 1.3)
	end
	camera:GetPropertyChangedSignal("ViewportSize"):Connect(update)
	update()
	return scale
end

function UI.formatTime(seconds: number): string
	seconds = math.max(0, math.floor(seconds))
	return string.format("%02d:%02d", seconds // 60, seconds % 60)
end

return UI

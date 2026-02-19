import uuid
import xml.sax.saxutils
import math

# --- Lua Scripts ---

MAIN_SCRIPT_LUA = """
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")
local Debris = game:GetService("Debris")

-- Configuration
local PASSIVE_GAIN = 1
local ZONE_BONUS = 10
local REBIRTH_BASE_COST = 100
local THRONE_POSITION = Vector3.new(0, 5, 0)
local ZONE_RADIUS = 15

-- Remote Events
local rebirthEvent = Instance.new("RemoteEvent")
rebirthEvent.Name = "RebirthEvent"
rebirthEvent.Parent = ReplicatedStorage

local buyEvent = Instance.new("RemoteEvent")
buyEvent.Name = "BuyEvent"
buyEvent.Parent = ReplicatedStorage

-- King Status GUI Template
local kingGuiTemplate = Instance.new("BillboardGui")
kingGuiTemplate.Name = "KingOverhead"
kingGuiTemplate.Size = UDim2.new(0, 200, 0, 50)
kingGuiTemplate.StudsOffset = Vector3.new(0, 3, 0)
kingGuiTemplate.AlwaysOnTop = true

local kingLabel = Instance.new("TextLabel")
kingLabel.Parent = kingGuiTemplate
kingLabel.Size = UDim2.new(1, 0, 1, 0)
kingLabel.BackgroundTransparency = 1
kingLabel.Text = "👑 THE KING 👑"
kingLabel.TextColor3 = Color3.fromRGB(255, 215, 0)
kingLabel.TextStrokeTransparency = 0
kingLabel.TextScaled = true
kingLabel.Font = Enum.Font.FredokaOne

-- State
local currentKing = nil

-- Function to calculate cost
local function getRebirthCost(rebirths)
    return REBIRTH_BASE_COST * (rebirths + 1)
end

-- Player Setup
Players.PlayerAdded:Connect(function(player)
    -- Create Leaderstats
    local leaderstats = Instance.new("Folder")
    leaderstats.Name = "leaderstats"
    leaderstats.Parent = player

    local brainrot = Instance.new("IntValue")
    brainrot.Name = "Brainrot"
    brainrot.Value = 0
    brainrot.Parent = leaderstats

    local rebirths = Instance.new("IntValue")
    rebirths.Name = "Rebirths"
    rebirths.Value = 0
    rebirths.Parent = leaderstats

    -- Give Sword on Respawn
    player.CharacterAdded:Connect(function(char)
        local swordTemplate = ServerStorage:FindFirstChild("KingSword")
        if swordTemplate then
            local sword = swordTemplate:Clone()
            sword.Parent = player.Backpack
        end

        -- Spawn Area (Offset from throne)
        char:MoveTo(Vector3.new(0, 10, 40))
    end)
end)

-- Rebirth Handler
rebirthEvent.OnServerEvent:Connect(function(player)
    local ls = player:FindFirstChild("leaderstats")
    if not ls then return end

    local cost = getRebirthCost(ls.Rebirths.Value)
    if ls.Brainrot.Value >= cost then
        ls.Brainrot.Value = 0
        ls.Rebirths.Value = ls.Rebirths.Value + 1
        player:LoadCharacter() -- Reset character on rebirth
    end
end)

-- Shop Handler
buyEvent.OnServerEvent:Connect(function(player, item)
    local ls = player:FindFirstChild("leaderstats")
    if not ls then return end
    local char = player.Character
    if not char then return end
    local hum = char:FindFirstChild("Humanoid")
    if not hum then return end

    local price = 0
    if item == "Speed" then price = 500 end
    if item == "Jump" then price = 500 end

    if ls.Brainrot.Value >= price then
        ls.Brainrot.Value = ls.Brainrot.Value - price
        if item == "Speed" then hum.WalkSpeed = hum.WalkSpeed + 8 end
        if item == "Jump" then hum.JumpPower = hum.JumpPower + 20 end
    end
end)

-- Main Game Loop (Passive Gain + King Check)
spawn(function()
    while true do
        wait(1)

        -- Find new King
        local newKing = nil
        local closestDist = ZONE_RADIUS

        for _, player in pairs(Players:GetPlayers()) do
            if player:FindFirstChild("leaderstats") and player.Character and player.Character:FindFirstChild("HumanoidRootPart") then
                local hrp = player.Character.HumanoidRootPart
                local dist = (hrp.Position - THRONE_POSITION).Magnitude

                -- Passive Gain
                local mult = player.leaderstats.Rebirths.Value + 1
                local gain = PASSIVE_GAIN * mult

                if dist < ZONE_RADIUS then
                    if dist < closestDist then
                        closestDist = dist
                        newKing = player
                    end
                end

                player.leaderstats.Brainrot.Value = player.leaderstats.Brainrot.Value + gain
            end
        end

        -- Handle King Status
        if newKing then
            -- Award King Bonus
            local mult = newKing.leaderstats.Rebirths.Value + 1
            newKing.leaderstats.Brainrot.Value = newKing.leaderstats.Brainrot.Value + (ZONE_BONUS * mult)

            -- Visuals
            if currentKing ~= newKing then
                -- Remove from old king
                if currentKing and currentKing.Character and currentKing.Character:FindFirstChild("Head") then
                    local oldGui = currentKing.Character.Head:FindFirstChild("KingOverhead")
                    if oldGui then oldGui:Destroy() end
                end

                -- Add to new king
                if newKing.Character and newKing.Character:FindFirstChild("Head") then
                    local gui = kingGuiTemplate:Clone()
                    gui.Parent = newKing.Character.Head
                end
                currentKing = newKing
            end
        else
            -- No one is king
            if currentKing and currentKing.Character and currentKing.Character:FindFirstChild("Head") then
                local oldGui = currentKing.Character.Head:FindFirstChild("KingOverhead")
                if oldGui then oldGui:Destroy() end
            end
            currentKing = nil
        end
    end
end)
"""

SWORD_SCRIPT_LUA = """
local tool = script.Parent
local handle = tool:WaitForChild("Handle")

local DAMAGE = 15
local STEAL_AMOUNT = 10
local COOLDOWN = 0.6
local isSwinging = false
local canAttack = true

-- Particle Setup
local emitter = Instance.new("ParticleEmitter")
emitter.Parent = handle
emitter.Texture = "rbxassetid://243098098" -- Sparkle texture
emitter.Color = ColorSequence.new(Color3.fromRGB(255, 0, 0))
emitter.Rate = 0
emitter.Speed = NumberRange.new(5, 10)
emitter.Lifetime = NumberRange.new(0.5, 1)
emitter.SpreadAngle = Vector2.new(360, 360)
emitter.Enabled = true -- Controlled by Rate

tool.Activated:Connect(function()
    if not canAttack then return end
    canAttack = false
    isSwinging = true

    -- Visual Feedback
    emitter:Emit(10)

    wait(0.3) -- Active hit window
    isSwinging = false
    wait(COOLDOWN - 0.3)
    canAttack = true
end)

handle.Touched:Connect(function(hit)
    if not isSwinging then return end

    local char = hit.Parent
    local hum = char:FindFirstChild("Humanoid")

    if hum and char ~= tool.Parent then
        local attacker = game.Players:GetPlayerFromCharacter(tool.Parent)
        local victim = game.Players:GetPlayerFromCharacter(char)

        if hum:FindFirstChild("HitDebounce") then return end

        local debounce = Instance.new("BoolValue")
        debounce.Name = "HitDebounce"
        debounce.Parent = hum
        game:GetService("Debris"):AddItem(debounce, 0.4)

        hum:TakeDamage(DAMAGE)

        -- Steal Logic
        if attacker and victim and victim:FindFirstChild("leaderstats") and attacker:FindFirstChild("leaderstats") then
             local steal = STEAL_AMOUNT
             if victim.leaderstats.Brainrot.Value < steal then
                 steal = victim.leaderstats.Brainrot.Value
             end

             if steal > 0 then
                 victim.leaderstats.Brainrot.Value = victim.leaderstats.Brainrot.Value - steal
                 attacker.leaderstats.Brainrot.Value = attacker.leaderstats.Brainrot.Value + steal

                 -- Steal Effect
                 local highlight = Instance.new("Highlight")
                 highlight.Adornee = char
                 highlight.FillColor = Color3.fromRGB(255, 0, 0)
                 highlight.OutlineColor = Color3.fromRGB(0, 0, 0)
                 highlight.Parent = char
                 game:GetService("Debris"):AddItem(highlight, 0.3)
             end
        end
    end
end)
"""

GUI_LOCAL_SCRIPT_LUA = """
local player = game.Players.LocalPlayer
local pGui = player:WaitForChild("PlayerGui")
local screenGui = script.Parent
local mainFrame = screenGui:WaitForChild("MainFrame")
local statsLabel = mainFrame:WaitForChild("StatsLabel")
local rebirthBtn = mainFrame:WaitForChild("RebirthButton")
local shopFrame = screenGui:WaitForChild("ShopFrame")

local remoteRebirth = game.ReplicatedStorage:WaitForChild("RebirthEvent")
local remoteBuy = game.ReplicatedStorage:WaitForChild("BuyEvent")

local REBIRTH_BASE_COST = 100

-- Stats Loop
game:GetService("RunService").RenderStepped:Connect(function()
    if player:FindFirstChild("leaderstats") then
        local brainrot = player.leaderstats.Brainrot.Value
        local rebirths = player.leaderstats.Rebirths.Value
        local cost = REBIRTH_BASE_COST * (rebirths + 1)

        statsLabel.Text = "🧠 Brainrot: " .. brainrot .. "\\n🔄 Rebirths: " .. rebirths .. "\\n💰 Rebirth Cost: " .. cost

        if brainrot >= cost then
            rebirthBtn.BackgroundColor3 = Color3.fromRGB(0, 200, 0)
        else
            rebirthBtn.BackgroundColor3 = Color3.fromRGB(200, 50, 50)
        end
    end
end)

rebirthBtn.MouseButton1Click:Connect(function()
    remoteRebirth:FireServer()
end)

-- Shop Buttons
local speedBtn = shopFrame:WaitForChild("BuySpeed")
local jumpBtn = shopFrame:WaitForChild("BuyJump")

speedBtn.MouseButton1Click:Connect(function()
    remoteBuy:FireServer("Speed")
end)

jumpBtn.MouseButton1Click:Connect(function()
    remoteBuy:FireServer("Jump")
end)
"""

# --- XML Generation Helper ---

class RobloxItem:
    def __init__(self, class_name, name=None, properties=None, referent=None):
        self.class_name = class_name
        self.name = name if name else class_name
        self.properties = properties if properties else {}
        self.children = []
        self.referent = referent if referent else f"RBX{uuid.uuid4().hex.upper()}"

    def add_child(self, item):
        self.children.append(item)
        return item

    def to_xml(self, indent_level=1):
        indent = "\t" * indent_level
        xml_str = f'{indent}<Item class="{self.class_name}" referent="{self.referent}">\n'

        # Properties
        xml_str += f'{indent}\t<Properties>\n'
        xml_str += f'{indent}\t\t<string name="Name">{self.name}</string>\n'

        for prop_name, (prop_type, prop_value) in self.properties.items():
            if prop_type == "String":
                if prop_name == "Source":
                     # Simple CDATA wrapper for scripts
                     xml_str += f'{indent}\t\t<ProtectedString name="{prop_name}"><![CDATA[{prop_value}]]></ProtectedString>\n'
                else:
                    xml_str += f'{indent}\t\t<string name="{prop_name}">{prop_value}</string>\n'
            elif prop_type == "Bool":
                val_str = "true" if prop_value else "false"
                xml_str += f'{indent}\t\t<bool name="{prop_name}">{val_str}</bool>\n'
            elif prop_type == "Float":
                xml_str += f'{indent}\t\t<float name="{prop_name}">{prop_value}</float>\n'
            elif prop_type == "Double":
                xml_str += f'{indent}\t\t<double name="{prop_name}">{prop_value}</double>\n'
            elif prop_type == "Int":
                xml_str += f'{indent}\t\t<int name="{prop_name}">{prop_value}</int>\n'
            elif prop_type == "Color3":
                r, g, b = prop_value
                xml_str += f'{indent}\t\t<Color3 name="{prop_name}">\n'
                xml_str += f'{indent}\t\t\t<R>{r}</R><G>{g}</G><B>{b}</B>\n'
                xml_str += f'{indent}\t\t</Color3>\n'
            elif prop_type == "Vector3":
                 x, y, z = prop_value
                 xml_str += f'{indent}\t\t<Vector3 name="{prop_name}">\n'
                 xml_str += f'{indent}\t\t\t<X>{x}</X><Y>{y}</Y><Z>{z}</Z>\n'
                 xml_str += f'{indent}\t\t</Vector3>\n'
            elif prop_type == "UDim2":
                 xs, xo, ys, yo = prop_value
                 xml_str += f'{indent}\t\t<UDim2 name="{prop_name}">\n'
                 xml_str += f'{indent}\t\t\t<XS>{xs}</XS><XO>{xo}</XO><YS>{ys}</YS><YO>{yo}</YO>\n'
                 xml_str += f'{indent}\t\t</UDim2>\n'
            elif prop_type == "Ref":
                xml_str += f'{indent}\t\t<Ref name="{prop_name}">{prop_value}</Ref>\n'
            elif prop_type == "Token": # For Enums
                xml_str += f'{indent}\t\t<token name="{prop_name}">{prop_value}</token>\n'

        xml_str += f'{indent}\t</Properties>\n'

        # Children
        for child in self.children:
            xml_str += child.to_xml(indent_level + 1)

        xml_str += f'{indent}</Item>\n'
        return xml_str

def generate_roblox_file():
    root_header = """<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">
	<External>null</External>
	<External>nil</External>"""

    # 1. Workspace
    workspace = RobloxItem("Workspace", properties={
        "FilteringEnabled": ("Bool", True)
    })

    # Baseplate
    baseplate = RobloxItem("Part", "Baseplate", {
        "Size": ("Vector3", (200, 1, 200)),
        "Position": ("Vector3", (0, -0.5, 0)),
        "Anchored": ("Bool", True),
        "Locked": ("Bool", True),
        "Color3": ("Color3", (0.2, 0.4, 0.2)), # Grass Green
        "Material": ("String", "Grass")
    })
    workspace.add_child(baseplate)

    # --- MAP GENERATION ---

    # Castle Walls (Loop)
    wall_size = 80
    wall_height = 10
    wall_thick = 2

    # Four walls
    wall_positions = [
        ((0, wall_height/2, wall_size), (wall_size*2, wall_height, wall_thick)), # Back
        ((0, wall_height/2, -wall_size), (wall_size*2, wall_height, wall_thick)), # Front
        ((wall_size, wall_height/2, 0), (wall_thick, wall_height, wall_size*2)), # Right
        ((-wall_size, wall_height/2, 0), (wall_thick, wall_height, wall_size*2)), # Left
    ]

    for i, (pos, size) in enumerate(wall_positions):
        wall = RobloxItem("Part", f"Wall_{i}", {
            "Size": ("Vector3", size),
            "Position": ("Vector3", pos),
            "Anchored": ("Bool", True),
            "Color3": ("Color3", (0.4, 0.4, 0.4)),
            "Material": ("String", "Cobblestone")
        })
        workspace.add_child(wall)

    # Throne Area
    throne_base = RobloxItem("Part", "ThroneBase", {
        "Size": ("Vector3", (20, 2, 20)),
        "Position": ("Vector3", (0, 1, 0)),
        "Anchored": ("Bool", True),
        "Color3": ("Color3", (0.3, 0.1, 0.1)),
        "Material": ("String", "WoodPlanks")
    })
    workspace.add_child(throne_base)

    # Throne Model
    throne_seat = RobloxItem("Part", "ThroneSeat", {
        "Size": ("Vector3", (6, 2, 6)),
        "Position": ("Vector3", (0, 3, 0)),
        "Anchored": ("Bool", True),
        "Color3": ("Color3", (1, 0.8, 0)), # Gold
        "Material": ("String", "Metal")
    })
    workspace.add_child(throne_seat)

    throne_back = RobloxItem("Part", "ThroneBack", {
        "Size": ("Vector3", (6, 8, 2)),
        "Position": ("Vector3", (0, 7, 2)), # Back of the seat
        "Anchored": ("Bool", True),
        "Color3": ("Color3", (0.6, 0, 0)), # Red Velvet
        "Material": ("String", "Fabric")
    })
    workspace.add_child(throne_back)

    # Zone Marker (Visual)
    zone_marker = RobloxItem("Part", "ZoneMarker", {
        "Size": ("Vector3", (30, 0.2, 30)),
        "Position": ("Vector3", (0, 2.1, 0)),
        "Anchored": ("Bool", True),
        "CanCollide": ("Bool", False),
        "Transparency": ("Float", 0.5),
        "Color3": ("Color3", (1, 0.84, 0)),
        "Material": ("String", "Neon"),
        "Shape": ("String", "Cylinder")
    })
    # Cylinder rotation is weird, let's just accept it might be rotated wrong or just use a block if lazy.
    # Actually Cylinder lies on X axis. To make it a flat disc on the ground, we need to rotate it 90 deg on Z.
    # But we can't easily set Rotation (CFrame) in simple XML properties without full Matrix.
    # So we use a Block for the marker to be safe.
    zone_marker.properties["Shape"] = ("String", "Block")
    workspace.add_child(zone_marker)


    # 2. Lighting (Atmospheric)
    lighting = RobloxItem("Lighting", properties={
        "Ambient": ("Color3", (0.2, 0.2, 0.2)),
        "Brightness": ("Float", 1.5),
        "TimeOfDay": ("String", "17:30:00"), # Sunset/Dusk
        "OutdoorAmbient": ("Color3", (0.5, 0.4, 0.3)),
        "ShadowSoftness": ("Float", 0.2)
    })

    bloom = RobloxItem("BloomEffect", "Bloom", {
        "Intensity": ("Float", 0.4),
        "Size": ("Float", 24.0),
        "Threshold": ("Float", 0.8)
    })
    lighting.add_child(bloom)

    # 3. ServerScriptService
    sss = RobloxItem("ServerScriptService")
    main_script = RobloxItem("Script", "MainGameScript", {
        "Source": ("String", MAIN_SCRIPT_LUA)
    })
    sss.add_child(main_script)

    # 4. ServerStorage
    ss = RobloxItem("ServerStorage")
    sword = RobloxItem("Tool", "KingSword", {
        "CanBeDropped": ("Bool", False),
        "RequiresHandle": ("Bool", True)
    })
    handle = RobloxItem("Part", "Handle", {
        "Size": ("Vector3", (0.5, 4, 0.5)),
        "Color3": ("Color3", (0.8, 0.8, 0.9)),
        "Material": ("String", "Neon"), # Glowing sword
        "Transparency": ("Float", 0.0)
    })
    sword_script = RobloxItem("Script", "SwordLogic", {
        "Source": ("String", SWORD_SCRIPT_LUA)
    })
    sword.add_child(handle)
    sword.add_child(sword_script)
    ss.add_child(sword)

    # 5. StarterGui
    starter_gui = RobloxItem("StarterGui")
    screen_gui = RobloxItem("ScreenGui", "GameGui")

    # Main Stats Frame
    main_frame = RobloxItem("Frame", "MainFrame", {
        "Size": ("UDim2", (0.25, 0, 0.2, 0)),
        "Position": ("UDim2", (0.02, 0, 0.78, 0)),
        "BackgroundColor3": ("Color3", (0.1, 0.1, 0.1)),
        "BackgroundTransparency": ("Float", 0.3),
        "BorderSizePixel": ("Int", 2)
    })

    stats_label = RobloxItem("TextLabel", "StatsLabel", {
        "Size": ("UDim2", (1, 0, 0.7, 0)),
        "Position": ("UDim2", (0, 0, 0, 0)),
        "BackgroundTransparency": ("Float", 1.0),
        "TextColor3": ("Color3", (1, 1, 1)),
        "TextScaled": ("Bool", True),
        "Text": ("String", "Loading..."),
        "Font": ("Token", 18) # GothamBold
    })

    rebirth_btn = RobloxItem("TextButton", "RebirthButton", {
        "Size": ("UDim2", (0.9, 0, 0.25, 0)),
        "Position": ("UDim2", (0.05, 0, 0.7, 0)),
        "BackgroundColor3": ("Color3", (0.8, 0, 0)),
        "TextColor3": ("Color3", (1, 1, 1)),
        "TextScaled": ("Bool", True),
        "Text": ("String", "REBIRTH (Reset Stats)"),
        "Font": ("Token", 18)
    })

    main_frame.add_child(stats_label)
    main_frame.add_child(rebirth_btn)

    # Shop Frame
    shop_frame = RobloxItem("Frame", "ShopFrame", {
        "Size": ("UDim2", (0.2, 0, 0.3, 0)),
        "Position": ("UDim2", (0.78, 0, 0.4, 0)),
        "BackgroundColor3": ("Color3", (0.15, 0.15, 0.2)),
        "BackgroundTransparency": ("Float", 0.1),
        "BorderSizePixel": ("Int", 2)
    })

    shop_title = RobloxItem("TextLabel", "Title", {
        "Size": ("UDim2", (1, 0, 0.2, 0)),
        "BackgroundTransparency": ("Float", 1.0),
        "Text": ("String", "SHOP"),
        "TextColor3": ("Color3", (1, 1, 0)),
        "TextScaled": ("Bool", True),
        "Font": ("Token", 19) # GothamBlack
    })

    buy_speed = RobloxItem("TextButton", "BuySpeed", {
        "Size": ("UDim2", (0.9, 0, 0.3, 0)),
        "Position": ("UDim2", (0.05, 0, 0.25, 0)),
        "BackgroundColor3": ("Color3", (0, 0.5, 0.8)),
        "Text": ("String", "Speed (+8) - 500 BR"),
        "TextColor3": ("Color3", (1, 1, 1)),
        "TextScaled": ("Bool", True)
    })

    buy_jump = RobloxItem("TextButton", "BuyJump", {
        "Size": ("UDim2", (0.9, 0, 0.3, 0)),
        "Position": ("UDim2", (0.05, 0, 0.6, 0)),
        "BackgroundColor3": ("Color3", (0, 0.5, 0.8)),
        "Text": ("String", "Jump (+20) - 500 BR"),
        "TextColor3": ("Color3", (1, 1, 1)),
        "TextScaled": ("Bool", True)
    })

    shop_frame.add_child(shop_title)
    shop_frame.add_child(buy_speed)
    shop_frame.add_child(buy_jump)

    local_script = RobloxItem("LocalScript", "GuiManager", {
        "Source": ("String", GUI_LOCAL_SCRIPT_LUA)
    })

    screen_gui.add_child(main_frame)
    screen_gui.add_child(shop_frame)
    screen_gui.add_child(local_script)
    starter_gui.add_child(screen_gui)

    # 6. ReplicatedStorage
    rep_storage = RobloxItem("ReplicatedStorage")

    # Combine all
    items = [workspace, lighting, sss, ss, starter_gui, rep_storage]

    # Write File
    with open("MedievalBrainrot.rbxlx", "w", encoding="utf-8") as f:
        f.write(root_header + "\n")
        for item in items:
            f.write(item.to_xml())
        f.write("</roblox>")

    print("MedievalBrainrot.rbxlx generated successfully.")

if __name__ == "__main__":
    generate_roblox_file()

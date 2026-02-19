import uuid
import xml.sax.saxutils
import math
import random

# --- Lua Scripts (Unchanged mostly, just game logic) ---
# We keep the logic clean and consistent.

MAIN_SCRIPT_LUA = """
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")
local Debris = game:GetService("Debris")

-- Configuration
local PASSIVE_GAIN = 1
local ZONE_BONUS = 15
local REBIRTH_BASE_COST = 200
local THRONE_POSITION = Vector3.new(0, 15, 0)
local ZONE_RADIUS = 25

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
kingGuiTemplate.Size = UDim2.new(0, 250, 0, 70)
kingGuiTemplate.StudsOffset = Vector3.new(0, 4, 0)
kingGuiTemplate.AlwaysOnTop = true

local kingLabel = Instance.new("TextLabel")
kingLabel.Parent = kingGuiTemplate
kingLabel.Size = UDim2.new(1, 0, 0.6, 0)
kingLabel.BackgroundTransparency = 1
kingLabel.Text = "👑 THE KING 👑"
kingLabel.TextColor3 = Color3.fromRGB(255, 215, 0)
kingLabel.TextStrokeTransparency = 0
kingLabel.TextScaled = true
kingLabel.Font = Enum.Font.FredokaOne

local brainrotLabel = Instance.new("TextLabel")
brainrotLabel.Name = "Value"
brainrotLabel.Parent = kingGuiTemplate
brainrotLabel.Size = UDim2.new(1, 0, 0.4, 0)
brainrotLabel.Position = UDim2.new(0, 0, 0.6, 0)
brainrotLabel.BackgroundTransparency = 1
brainrotLabel.Text = "Generating Brainrot..."
brainrotLabel.TextColor3 = Color3.fromRGB(255, 100, 100)
brainrotLabel.TextStrokeTransparency = 0
brainrotLabel.TextScaled = true
brainrotLabel.Font = Enum.Font.GothamBold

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

        -- Spawn Area (Village Entrance)
        char:MoveTo(Vector3.new(0, 5, 120))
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
                -- 2D Distance (ignore height mostly)
                local dist = Vector3.new(hrp.Position.X, 0, hrp.Position.Z) - Vector3.new(THRONE_POSITION.X, 0, THRONE_POSITION.Z)
                dist = dist.Magnitude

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

local DAMAGE = 20
local STEAL_AMOUNT = 15
local COOLDOWN = 0.5
local isSwinging = false
local canAttack = true

-- Particle Setup
local emitter = Instance.new("ParticleEmitter")
emitter.Parent = handle
emitter.Texture = "rbxassetid://292289455" -- Sparkle/Blood
emitter.Color = ColorSequence.new(Color3.fromRGB(255, 0, 0))
emitter.Rate = 0
emitter.Speed = NumberRange.new(5, 8)
emitter.Lifetime = NumberRange.new(0.5, 0.8)
emitter.SpreadAngle = Vector2.new(360, 360)
emitter.Enabled = true

tool.Activated:Connect(function()
    if not canAttack then return end
    canAttack = false
    isSwinging = true

    -- Visual Feedback
    emitter:Emit(15)

    wait(0.25) -- Active hit window
    isSwinging = false
    wait(COOLDOWN - 0.25)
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
                 highlight.FillColor = Color3.fromRGB(200, 0, 0)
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

local REBIRTH_BASE_COST = 200

-- Stats Loop
game:GetService("RunService").RenderStepped:Connect(function()
    if player:FindFirstChild("leaderstats") then
        local brainrot = player.leaderstats.Brainrot.Value
        local rebirths = player.leaderstats.Rebirths.Value
        local cost = REBIRTH_BASE_COST * (rebirths + 1)

        statsLabel.Text = "🧠 BRAINROT: " .. brainrot .. "\\n🔄 REBIRTHS: " .. rebirths .. "\\n💰 COST: " .. cost

        if brainrot >= cost then
            rebirthBtn.BackgroundColor3 = Color3.fromRGB(0, 180, 0)
            rebirthBtn.Text = "REBIRTH NOW!"
        else
            rebirthBtn.BackgroundColor3 = Color3.fromRGB(180, 50, 50)
            rebirthBtn.Text = "NOT ENOUGH"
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
            elif prop_type == "Token":
                xml_str += f'{indent}\t\t<token name="{prop_name}">{prop_value}</token>\n'

        xml_str += f'{indent}\t</Properties>\n'

        for child in self.children:
            xml_str += child.to_xml(indent_level + 1)

        xml_str += f'{indent}</Item>\n'
        return xml_str

# --- Map Generation Functions ---

def create_block(name, size, pos, color, material, parent):
    part = RobloxItem("Part", name, {
        "Size": ("Vector3", size),
        "Position": ("Vector3", pos),
        "Anchored": ("Bool", True),
        "Color3": ("Color3", color),
        "Material": ("String", material),
        "TopSurface": ("String", "Smooth"),
        "BottomSurface": ("String", "Smooth")
    })
    parent.add_child(part)
    return part

def create_tower(parent, pos):
    # Base - Light Stone/Concrete instead of dark Cobblestone
    create_block("TowerBase", (15, 40, 15), pos, (0.7, 0.7, 0.75), "Slate", parent)
    # Battlements
    top_y = pos[1] + 20 + 2
    # Top Platform - Slightly darker Grey
    create_block("TowerTop", (17, 2, 17), (pos[0], top_y, pos[2]), (0.5, 0.5, 0.55), "Concrete", parent)
    # Merlons
    for dx in [-7, 0, 7]:
        for dz in [-7, 0, 7]:
            if dx == 0 and dz == 0: continue
            create_block("Merlon", (2, 3, 2), (pos[0]+dx, top_y+2.5, pos[2]+dz), (0.4, 0.4, 0.45), "Concrete", parent)

def create_tree(parent, pos):
    # Trunk - Darker Brown
    trunk_h = random.randint(10, 16)
    create_block("Trunk", (2, trunk_h, 2), (pos[0], trunk_h/2, pos[2]), (0.35, 0.2, 0.1), "Wood", parent)
    # Leaves - Vibrant Green, varied
    leaves_y = trunk_h - 2
    for _ in range(3):
        size = random.randint(8, 12)
        # Randomize green slightly
        g = random.uniform(0.5, 0.8)
        color = (0.1, g, 0.1)
        create_block("Leaves", (size, size/2, size), (pos[0], leaves_y, pos[2]), color, "Grass", parent)
        leaves_y += size/2.5

def create_house(parent, pos):
    # Randomize Wall Color/Material
    wall_mats = ["Brick", "Cobblestone", "WoodPlanks", "Slate"]
    wall_colors = [(0.8, 0.4, 0.4), (0.6, 0.6, 0.6), (0.7, 0.5, 0.3), (0.4, 0.4, 0.5)] # RedBrick, Grey, Wood, BlueSlate
    idx = random.randint(0, 3)

    # Main Cube
    create_block("HouseBody", (15, 12, 15), (pos[0], 6, pos[2]), wall_colors[idx], wall_mats[idx], parent)

    # Roof - Contrast Color (Dark Grey or Red)
    roof_color = (0.2, 0.2, 0.25) if idx != 1 else (0.5, 0.2, 0.2)

    wedge1 = RobloxItem("WedgePart", "Roof1", {
        "Size": ("Vector3", (15, 6, 7.5)), # X, Y, Z
        "Position": ("Vector3", (pos[0], 12+3, pos[2] + 3.75)), # Offset Z
        "Anchored": ("Bool", True),
        "Color3": ("Color3", roof_color),
        "Material": ("String", "Slate"),
        "Rotation": ("Vector3", (0, 0, 0)) # Default
    })
    parent.add_child(wedge1)

    wedge2 = RobloxItem("WedgePart", "Roof2", {
        "Size": ("Vector3", (15, 6, 7.5)),
        "Position": ("Vector3", (pos[0], 12+3, pos[2] - 3.75)),
        "Anchored": ("Bool", True),
        "Color3": ("Color3", roof_color),
        "Material": ("String", "Slate"),
        "Rotation": ("Vector3", (0, 180, 0)) # Rotate 180 Y
    })
    parent.add_child(wedge2)

def generate_roblox_file():
    root_header = """<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">
	<External>null</External>
	<External>nil</External>"""

    # 1. Workspace
    workspace = RobloxItem("Workspace", properties={
        "FilteringEnabled": ("Bool", True)
    })

    # Baseplate (Terrain Ground) - Lighter Green
    baseplate = RobloxItem("Part", "Ground", {
        "Size": ("Vector3", (600, 2, 600)),
        "Position": ("Vector3", (0, -1, 0)),
        "Anchored": ("Bool", True),
        "Locked": ("Bool", True),
        "Color3": ("Color3", (0.3, 0.6, 0.3)), # Vibrant Green
        "Material": ("String", "Grass")
    })
    workspace.add_child(baseplate)

    # Folders
    map_folder = RobloxItem("Folder", "Map")
    workspace.add_child(map_folder)

    # --- MOAT (Water) ---
    # Create a blue ring around the castle (Square ring)
    moat_positions = [
        ((0, -0.8, 80), (200, 1, 40)), # N
        ((0, -0.8, -80), (200, 1, 40)), # S
        ((80, -0.8, 0), (40, 1, 120)), # E (gap fill)
        ((-80, -0.8, 0), (40, 1, 120)) # W
    ]
    for i, (pos, size) in enumerate(moat_positions):
        create_block(f"Moat_{i}", size, pos, (0, 0.4, 0.8), "Foil", map_folder).properties["Transparency"] = ("Float", 0.3)

    # --- CASTLE WALLS & TOWERS ---
    wall_len = 120
    wall_h = 20
    wall_thick = 4

    # Towers at corners (+/- 60, +/- 60)
    create_tower(map_folder, (60, 20, 60))
    create_tower(map_folder, (60, 20, -60))
    create_tower(map_folder, (-60, 20, 60))
    create_tower(map_folder, (-60, 20, -60))

    # Walls - Light Stone
    create_block("WallN", (wall_len, wall_h, wall_thick), (0, wall_h/2, 60), (0.6, 0.6, 0.65), "Slate", map_folder)
    create_block("WallS", (wall_len, wall_h, wall_thick), (0, wall_h/2, -60), (0.6, 0.6, 0.65), "Slate", map_folder)
    create_block("WallE", (wall_thick, wall_h, wall_len), (60, wall_h/2, 0), (0.6, 0.6, 0.65), "Slate", map_folder)
    create_block("WallW", (wall_thick, wall_h, wall_len), (-60, wall_h/2, 0), (0.6, 0.6, 0.65), "Slate", map_folder)

    # Bridge (Over Moat South)
    create_block("Bridge", (20, 1, 50), (0, 0.5, 90), (0.5, 0.3, 0.2), "WoodPlanks", map_folder)

    # --- THRONE AREA (Central Hill) ---
    # Create a stepped hill - Grey/Stone
    create_block("Hill1", (50, 4, 50), (0, 2, 0), (0.4, 0.4, 0.45), "Slate", map_folder)
    create_block("Hill2", (40, 4, 40), (0, 6, 0), (0.45, 0.45, 0.5), "Slate", map_folder)
    create_block("Hill3", (30, 4, 30), (0, 10, 0), (0.5, 0.5, 0.55), "Slate", map_folder)

    # Throne - Gold & Red
    create_block("ThroneSeat", (8, 3, 8), (0, 12+1.5, 0), (1, 0.84, 0), "Metal", map_folder)
    create_block("ThroneBack", (8, 10, 2), (0, 12+5, 3), (0.8, 0, 0.1), "Fabric", map_folder)

    # Carpet - Royal Red
    create_block("Carpet", (6, 0.2, 40), (0, 12.1, 15), (0.8, 0, 0.1), "Fabric", map_folder)

    # --- VILLAGE (Outside Walls) ---
    # Generate houses randomly outside
    for _ in range(12):
        angle = random.uniform(0, 6.28)
        dist = random.uniform(110, 220) # Further out past moat
        x = math.cos(angle) * dist
        z = math.sin(angle) * dist
        create_house(map_folder, (x, 0, z))

    # --- FOREST ---
    for _ in range(60):
        angle = random.uniform(0, 6.28)
        dist = random.uniform(100, 280)
        x = math.cos(angle) * dist
        z = math.sin(angle) * dist
        create_tree(map_folder, (x, 0, z))

    # --- LIGHTING ---
    lighting = RobloxItem("Lighting", properties={
        "Ambient": ("Color3", (0.3, 0.3, 0.35)), # Slight Blue tint
        "Brightness": ("Float", 1.5),
        "TimeOfDay": ("String", "14:00:00"), # Afternoon (Brighter)
        "OutdoorAmbient": ("Color3", (0.6, 0.6, 0.65)),
        "GlobalShadows": ("Bool", True)
    })

    # SunRays for nice look
    sunrays = RobloxItem("SunRaysEffect", "SunRays", {"Intensity": ("Float", 0.15), "Spread": ("Float", 0.6)})
    bloom = RobloxItem("BloomEffect", "Bloom", {"Intensity": ("Float", 0.2), "Size": ("Float", 20)})
    atm = RobloxItem("Atmosphere", "Atmosphere", {
        "Density": ("Float", 0.3),
        "Offset": ("Float", 0),
        "Color": ("Color3", (0.6, 0.7, 0.9)), # Blueish Haze
        "Decay": ("Color3", (0.5, 0.5, 0.6)),
        "Glare": ("Float", 0.3),
        "Haze": ("Float", 1.5)
    })

    lighting.add_child(sunrays)
    lighting.add_child(bloom)
    lighting.add_child(atm)

    # 3. Services
    sss = RobloxItem("ServerScriptService")
    main_script = RobloxItem("Script", "MainGameScript", {
        "Source": ("String", MAIN_SCRIPT_LUA)
    })
    sss.add_child(main_script)

    ss = RobloxItem("ServerStorage")
    sword = RobloxItem("Tool", "KingSword", {
        "CanBeDropped": ("Bool", False),
        "RequiresHandle": ("Bool", True)
    })
    handle = RobloxItem("Part", "Handle", {
        "Size": ("Vector3", (0.4, 3.5, 0.4)),
        "Color3": ("Color3", (0, 1, 1)), # Cyan Neon Sword
        "Material": ("String", "Neon"),
        "Transparency": ("Float", 0.0)
    })
    sword_script = RobloxItem("Script", "SwordLogic", {
        "Source": ("String", SWORD_SCRIPT_LUA)
    })
    sword.add_child(handle)
    sword.add_child(sword_script)
    ss.add_child(sword)

    starter_gui = RobloxItem("StarterGui")
    screen_gui = RobloxItem("ScreenGui", "GameGui")

    # --- GUI DEFINITIONS ---
    main_frame = RobloxItem("Frame", "MainFrame", {
        "Size": ("UDim2", (0.3, 0, 0.25, 0)),
        "Position": ("UDim2", (0.02, 0, 0.73, 0)),
        "BackgroundColor3": ("Color3", (0, 0, 0)),
        "BackgroundTransparency": ("Float", 0.4),
        "BorderSizePixel": ("Int", 4),
        "BorderColor3": ("Color3", (1, 0.8, 0))
    })

    stats_label = RobloxItem("TextLabel", "StatsLabel", {
        "Size": ("UDim2", (1, 0, 0.6, 0)),
        "Position": ("UDim2", (0, 0, 0.05, 0)),
        "BackgroundTransparency": ("Float", 1.0),
        "TextColor3": ("Color3", (1, 1, 1)),
        "TextScaled": ("Bool", True),
        "Text": ("String", "Loading..."),
        "Font": ("Token", 19) # GothamBlack
    })

    rebirth_btn = RobloxItem("TextButton", "RebirthButton", {
        "Size": ("UDim2", (0.9, 0, 0.3, 0)),
        "Position": ("UDim2", (0.05, 0, 0.65, 0)),
        "BackgroundColor3": ("Color3", (0.8, 0, 0)),
        "TextColor3": ("Color3", (1, 1, 1)),
        "TextScaled": ("Bool", True),
        "Text": ("String", "REBIRTH"),
        "Font": ("Token", 19)
    })

    main_frame.add_child(stats_label)
    main_frame.add_child(rebirth_btn)

    shop_frame = RobloxItem("Frame", "ShopFrame", {
        "Size": ("UDim2", (0.2, 0, 0.35, 0)),
        "Position": ("UDim2", (0.78, 0, 0.35, 0)),
        "BackgroundColor3": ("Color3", (0, 0, 0)),
        "BackgroundTransparency": ("Float", 0.4),
        "BorderSizePixel": ("Int", 4),
        "BorderColor3": ("Color3", (0, 0.5, 1))
    })

    shop_title = RobloxItem("TextLabel", "Title", {
        "Size": ("UDim2", (1, 0, 0.15, 0)),
        "BackgroundTransparency": ("Float", 1.0),
        "Text": ("String", "⚡ ITEM SHOP ⚡"),
        "TextColor3": ("Color3", (0, 1, 1)),
        "TextScaled": ("Bool", True),
        "Font": ("Token", 19)
    })

    buy_speed = RobloxItem("TextButton", "BuySpeed", {
        "Size": ("UDim2", (0.9, 0, 0.35, 0)),
        "Position": ("UDim2", (0.05, 0, 0.2, 0)),
        "BackgroundColor3": ("Color3", (0, 0.3, 0.6)),
        "Text": ("String", "Speed (+8)\\n500 BR"),
        "TextColor3": ("Color3", (1, 1, 1)),
        "TextScaled": ("Bool", True),
        "Font": ("Token", 18)
    })

    buy_jump = RobloxItem("TextButton", "BuyJump", {
        "Size": ("UDim2", (0.9, 0, 0.35, 0)),
        "Position": ("UDim2", (0.05, 0, 0.6, 0)),
        "BackgroundColor3": ("Color3", (0, 0.3, 0.6)),
        "Text": ("String", "Jump (+20)\\n500 BR"),
        "TextColor3": ("Color3", (1, 1, 1)),
        "TextScaled": ("Bool", True),
        "Font": ("Token", 18)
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

    rep_storage = RobloxItem("ReplicatedStorage")

    items = [workspace, lighting, sss, ss, starter_gui, rep_storage]

    with open("MedievalBrainrot.rbxlx", "w", encoding="utf-8") as f:
        f.write(root_header + "\n")
        for item in items:
            f.write(item.to_xml())
        f.write("</roblox>")

    print("MedievalBrainrot.rbxlx generated successfully.")

if __name__ == "__main__":
    generate_roblox_file()

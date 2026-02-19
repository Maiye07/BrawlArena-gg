import uuid
import xml.sax.saxutils

# --- Lua Scripts ---

MAIN_SCRIPT_LUA = """
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

-- Configuration
local PASSIVE_GAIN = 1
local ZONE_BONUS = 5
local REBIRTH_BASE_COST = 100
local THRONE_POSITION = Vector3.new(0, 5, 0)
local ZONE_RADIUS = 15

-- Create RemoteEvent
local rebirthEvent = Instance.new("RemoteEvent")
rebirthEvent.Name = "RebirthEvent"
rebirthEvent.Parent = ReplicatedStorage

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

        -- Optional: Teleport to spawn area
        char:MoveTo(Vector3.new(0, 10, 30))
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
        -- Visual effect could go here
    end
end)

-- Main Game Loop (Passive Gain + Zone Check)
spawn(function()
    while true do
        wait(1)
        for _, player in pairs(Players:GetPlayers()) do
            if player:FindFirstChild("leaderstats") then
                local mult = player.leaderstats.Rebirths.Value + 1
                local gain = PASSIVE_GAIN * mult

                -- Check Zone (King of the Hill logic)
                if player.Character and player.Character:FindFirstChild("HumanoidRootPart") then
                    local hrp = player.Character.HumanoidRootPart
                    local dist = (hrp.Position - THRONE_POSITION).Magnitude
                    if dist < ZONE_RADIUS then
                        gain = gain + (ZONE_BONUS * mult)
                        -- Give visual feedback
                        local highlight = Instance.new("Highlight")
                        highlight.Adornee = player.Character
                        highlight.FillColor = Color3.fromRGB(255, 215, 0) -- Gold
                        highlight.OutlineColor = Color3.fromRGB(255, 255, 255)
                        highlight.Parent = player.Character
                        game:GetService("Debris"):AddItem(highlight, 0.9)
                    end
                end

                player.leaderstats.Brainrot.Value = player.leaderstats.Brainrot.Value + gain
            end
        end
    end
end)
"""

SWORD_SCRIPT_LUA = """
local tool = script.Parent
local handle = tool:WaitForChild("Handle")

local DAMAGE = 10
local STEAL_AMOUNT = 5
local COOLDOWN = 0.8
local isSwinging = false
local canAttack = true

tool.Activated:Connect(function()
    if not canAttack then return end
    canAttack = false
    isSwinging = true

    -- Visual swing (simple rotation animation could be added here if we had AnimationId)
    -- For now, just the logic window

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

        -- Tag check (simple debounce per swing logic missing, but functional for basic needs)
        -- To avoid multi-hit, usually we add a hit list per swing.
        -- For simplicity here, we rely on cooldown, though this allows hitting same person twice if they move into it?
        -- Let's add a quick debounce per touch.
        if hum:FindFirstChild("HitDebounce") then return end

        local debounce = Instance.new("BoolValue")
        debounce.Name = "HitDebounce"
        debounce.Parent = hum
        game:GetService("Debris"):AddItem(debounce, 0.5)

        hum:TakeDamage(DAMAGE)

        if attacker and victim and victim:FindFirstChild("leaderstats") and attacker:FindFirstChild("leaderstats") then
             local steal = STEAL_AMOUNT
             if victim.leaderstats.Brainrot.Value < steal then
                 steal = victim.leaderstats.Brainrot.Value
             end

             victim.leaderstats.Brainrot.Value = victim.leaderstats.Brainrot.Value - steal
             attacker.leaderstats.Brainrot.Value = attacker.leaderstats.Brainrot.Value + steal
        end
    end
end)
"""

GUI_LOCAL_SCRIPT_LUA = """
local player = game.Players.LocalPlayer
local pGui = player:WaitForChild("PlayerGui")
local screenGui = script.Parent
local frame = screenGui:WaitForChild("Frame")
local rebirthBtn = frame:WaitForChild("RebirthButton")
local infoLabel = frame:WaitForChild("InfoLabel")
local REBIRTH_BASE_COST = 100

local remote = game.ReplicatedStorage:WaitForChild("RebirthEvent")

game:GetService("RunService").RenderStepped:Connect(function()
    if player:FindFirstChild("leaderstats") then
        local brainrot = player.leaderstats.Brainrot.Value
        local rebirths = player.leaderstats.Rebirths.Value
        local cost = REBIRTH_BASE_COST * (rebirths + 1)

        infoLabel.Text = "Brainrot: " .. brainrot .. "\\nRebirths: " .. rebirths .. "\\nCost: " .. cost

        if brainrot >= cost then
            rebirthBtn.BackgroundColor3 = Color3.fromRGB(0, 255, 0) -- Green
        else
            rebirthBtn.BackgroundColor3 = Color3.fromRGB(200, 50, 50) -- Red
        end
    end
end)

rebirthBtn.MouseButton1Click:Connect(function()
    remote:FireServer()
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
                # Special handling for script source code to escape XML entities
                # Note: Roblox uses <ProtectedString name="Source"> for Scripts
                if prop_name == "Source":
                     escaped_val = xml.sax.saxutils.escape(prop_value)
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
                # Expecting tuple (r, g, b) 0-1 range? No, XML uses 0-1 float usually, let's check format.
                # Actually, standard Color3uint8 is often used, but Color3 tag uses floats.
                # Let's use Color3 tag: <Color3 name="Color">R G B</Color3>
                # But actually checking standard format...
                # It uses <Color3 name="Color">
                #   <R>0.5</R><G>0.5</G><B>0.5</B>
                # </Color3>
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
            # Add other types as needed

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
        "Color3": ("Color3", (0.3, 0.3, 0.3)), # Dark Grey
        "Material": ("String", "Slate")
    })
    workspace.add_child(baseplate)

    # Throne Base
    throne_base = RobloxItem("Part", "ThroneBase", {
        "Shape": ("String", "Cylinder"),
        "Size": ("Vector3", (2, 10, 10)), # Cylinder size is weird: X is length, Y/Z diameter? Or Y length?
        # Actually CylinderMesh: Scale logic applies. But for Part with Shape=Cylinder:
        # Size.X is length (height of cylinder if rotated), Y and Z are diameter.
        # Let's use a Block for simplicity to avoid rotation confusion, or verify.
        # Cylinder: Height is X axis in local space.
        # Let's stick to Block for the base to be safe, or just a nice platform.
        "Size": ("Vector3", (20, 2, 20)),
        "Position": ("Vector3", (0, 1, 0)),
        "Anchored": ("Bool", True),
        "Color3": ("Color3", (0.5, 0.2, 0)), # Brown/Wood
        "Material": ("String", "WoodPlanks")
    })
    workspace.add_child(throne_base)

    # Throne Chair (Visual)
    throne_chair = RobloxItem("Part", "ThroneChair", {
        "Size": ("Vector3", (4, 6, 4)),
        "Position": ("Vector3", (0, 5, 0)),
        "Anchored": ("Bool", True),
        "Color3": ("Color3", (1, 0.84, 0)), # Gold
        "Material": ("String", "Metal")
    })
    workspace.add_child(throne_chair)

    # 2. Lighting
    lighting = RobloxItem("Lighting", properties={
        "Ambient": ("Color3", (0.5, 0.5, 0.5)),
        "Brightness": ("Float", 2.0),
        "TimeOfDay": ("String", "14:00:00")
    })

    # 3. ServerScriptService
    sss = RobloxItem("ServerScriptService")
    main_script = RobloxItem("Script", "MainGameScript", {
        "Source": ("String", MAIN_SCRIPT_LUA)
    })
    sss.add_child(main_script)

    # 4. ServerStorage (Holds Sword)
    ss = RobloxItem("ServerStorage")
    sword = RobloxItem("Tool", "KingSword", {
        "CanBeDropped": ("Bool", False),
        "RequiresHandle": ("Bool", True)
    })
    handle = RobloxItem("Part", "Handle", {
        "Size": ("Vector3", (0.5, 3, 0.5)),
        "Color3": ("Color3", (0.8, 0.8, 0.8)),
        "Material": ("String", "Metal")
    })
    sword_script = RobloxItem("Script", "SwordLogic", {
        "Source": ("String", SWORD_SCRIPT_LUA)
    })
    sword.add_child(handle)
    sword.add_child(sword_script)
    ss.add_child(sword)

    # 5. StarterGui
    starter_gui = RobloxItem("StarterGui")
    screen_gui = RobloxItem("ScreenGui", "RebirthGui")
    frame = RobloxItem("Frame", "Frame", {
        "Size": ("UDim2", (0.3, 0, 0.2, 0)),
        "Position": ("UDim2", (0.05, 0, 0.75, 0)),
        "BackgroundColor3": ("Color3", (0.2, 0.2, 0.2)),
        "BackgroundTransparency": ("Float", 0.2)
    })

    info_label = RobloxItem("TextLabel", "InfoLabel", {
        "Size": ("UDim2", (1, 0, 0.6, 0)),
        "Position": ("UDim2", (0, 0, 0, 0)),
        "BackgroundTransparency": ("Float", 1.0),
        "TextColor3": ("Color3", (1, 1, 1)),
        "TextScaled": ("Bool", True),
        "Text": ("String", "Loading...")
    })

    rebirth_btn = RobloxItem("TextButton", "RebirthButton", {
        "Size": ("UDim2", (0.8, 0, 0.3, 0)),
        "Position": ("UDim2", (0.1, 0, 0.65, 0)),
        "BackgroundColor3": ("Color3", (0.8, 0, 0)),
        "TextColor3": ("Color3", (1, 1, 1)),
        "TextScaled": ("Bool", True),
        "Text": ("String", "REBIRTH")
    })

    local_script = RobloxItem("LocalScript", "GuiManager", {
        "Source": ("String", GUI_LOCAL_SCRIPT_LUA)
    })

    frame.add_child(info_label)
    frame.add_child(rebirth_btn)
    screen_gui.add_child(frame)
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

ApStationWarp = ApStationWarp or {
  did_install = false,
  visited = {},
  pending = nil,
  prompt_open = false,
  a_was = false,
  b_was = false,
  y_was = false,

  seen_start = nil,
  seen_scenario = nil,
  level_id = "c10_samus",
}

local BB_KEY = "AP_VisitedStations"
local BB_USED_PREFIX = "AP_StationUsed_"
local MSG_KEY = "GUI_AP_STATION_WARP"
local HIGHLIGHT_LABEL = "IngameMenuRoot.mapmenucomposition.CLabelHighlightIcons"
local HIGHLIGHT_HINT = "#GUI_MAPMENU_LABEL_HIGHLIGHT_ICONS"
local WARP_HINT = "#GUI_AP_STATION_WARP_HINT"
local POPUP_INPUT_LOCK = "ApStationWarpPopup"


local KIND_NOUN = {
  save = "save station",
  map = "map station",
  nav = "network station",
}

local SAVE_PLATFORM_CHARCLASSES = {
  weightactivatedplatform_save = true,
  weightactivatedplatform_access = true,
  weightactivatedplatform_map = true,
}


-- Scenario, station kind, map icon actor, spawn platform, region, area.
local CATALOG = {
  { "s010_cave", "map", "PRP_CV_MapStation001", "PRP_CV_MapStation001_WeightPlate", "Artaria", "Map Station" },
  { "s010_cave", "nav", "PRP_CV_AccessPoint001", "PRP_CV_AccessPoint001_WeightPlate", "Artaria", "Navigation Station South" },
  { "s010_cave", "nav", "PRP_CV_AccessPoint002", "PRP_CV_AccessPoint002_WeightPlate", "Artaria", "Navigation Station North" },
  { "s010_cave", "save", "PRP_CV_SaveStation001", "PRP_CV_SaveStation001_WeightPlate", "Artaria", "Save Station South" },
  { "s010_cave", "save", "PRP_CV_SaveStation002", "PRP_CV_SaveStation002_WeightPlate", "Artaria", "Save Station East" },
  { "s010_cave", "save", "PRP_CV_SaveStation003", "PRP_CV_SaveStation003_WeightPlate", "Artaria", "Save Station West" },
  { "s010_cave", "save", "PRP_CV_SaveStation004", "PRP_CV_SaveStation004_WeightPlate", "Artaria", "Save Station North" },
  { "s020_magma", "map", "maproom", "maproom_platform", "Cataris", "Map Station" },
  { "s020_magma", "nav", "accesspoint", "accesspoint_platform", "Cataris", "Navigation Station Southeast" },
  { "s020_magma", "nav", "accesspoint_000", "accesspoint_platform_000", "Cataris", "Navigation Station Northwest" },
  { "s020_magma", "save", "savestation_000", "savestation_000_platform", "Cataris", "Save Station West" },
  { "s020_magma", "save", "savestation_001", "savestation_001_platform", "Cataris", "Save Station East" },
  { "s030_baselab", "map", "maproom_000", "maproom_000_platform", "Dairon", "Map Station" },
  { "s030_baselab", "nav", "accesspoint_000", "accesspoint_000_platform", "Dairon", "Navigation Station South" },
  { "s030_baselab", "nav", "accesspoint_001", "accesspoint_001_platform", "Dairon", "Navigation Station North" },
  { "s030_baselab", "save", "savestation_000", "savestation_000_platform", "Dairon", "Save Station East" },
  { "s030_baselab", "save", "savestation_001", "savestation_001_platform", "Dairon", "Save Station West" },
  { "s040_aqua", "map", "maproom", "maproom_platform", "Burenia", "Map Station" },
  { "s040_aqua", "nav", "accesspoint_000", "accesspoint_000_platform", "Burenia", "Navigation Station North" },
  { "s040_aqua", "nav", "accesspoint_001", "accesspoint_001_platform", "Burenia", "Navigation Station South" },
  { "s040_aqua", "save", "savestation_000", "savestation_000_platform", "Burenia", "Save Station Middle" },
  { "s040_aqua", "save", "savestation_001", "savestation_001_platform", "Burenia", "Save Station South" },
  { "s040_aqua", "save", "savestation_002", "savestation_002_platform", "Burenia", "Save Station North" },
  { "s050_forest", "map", "maproom", "maproom_platform", "Ghavoran", "Map Station" },
  { "s050_forest", "nav", "accesspoint_000", "accesspoint_000_platform", "Ghavoran", "Navigation Station" },
  { "s050_forest", "save", "savestation", "weightactivatedplatform_save", "Ghavoran", "Save Station East" },
  { "s050_forest", "save", "savestation_000", "savestation_000_platform", "Ghavoran", "Save Station Center" },
  { "s060_quarantine", "save", "savestation", "weightactivatedplatform_save", "Elun", "Save Station" },
  { "s070_basesanc", "map", "maproom", "maproom_platform", "Ferenia", "Map Station" },
  { "s070_basesanc", "nav", "accesspoint_000", "accesspoint_000_platform", "Ferenia", "Navigation Station" },
  { "s070_basesanc", "save", "savestation_000", "savestation_000_platform", "Ferenia", "Save Station North" },
  { "s070_basesanc", "save", "savestation_001", "savestation_001_platform", "Ferenia", "Save Station Southeast" },
  { "s080_shipyard", "nav", "accesspoint_000", "weightactivatedplatform_access_000", "Hanubia", "Navigation Station" },
  { "s090_skybase", "save", "savestation_000", "savestation_000_platform", "Itorash", "Save Station" },
}

local function log(msg)
  if Game and Game.LogWarn then
    Game.LogWarn(0, "[ApStationWarp] " .. tostring(msg))
  end
end

local function entry_from_row(row)
  return {
    scenario = row[1],
    kind = row[2],
    usable = row[3],
    plate = row[4],
    region = row[5],
    area = row[6],
  }
end

local function build_index()
  local by_actor = {}
  local list = {}
  for _, row in ipairs(CATALOG) do
    local entry = entry_from_row(row)
    list[#list + 1] = entry
    by_actor[entry.scenario .. "|" .. entry.plate] = entry
    by_actor[entry.scenario .. "|" .. entry.usable] = entry
  end
  ApStationWarp.stations = list
  ApStationWarp.by_actor = by_actor
end

function ApStationWarp.IsEnabled()
  return Init ~= nil and Init.bStationMapWarp == true
end

local function set_popup_input_blocked(blocked)
  local held = ApStationWarp._popup_input_blocked == true
  if held == blocked or not (GUI and GUI.SetIgnoreInput) then
    return
  end


  if pcall(GUI.SetIgnoreInput, blocked, POPUP_INPUT_LOCK) then
    ApStationWarp._popup_input_blocked = blocked
    if GUI.FlushInput then
      pcall(GUI.FlushInput)
    end
  end
end

local function inputs(...)
  if not Input or not Input.CheckInputs then
    return false
  end
  local ok, held = pcall(Input.CheckInputs, ...)
  return ok and held == true
end


local function bor32(a, b)
  a = math.floor(tonumber(a) or 0)
  b = math.floor(tonumber(b) or 0)
  if a < 0 then
    a = 0
  end
  if b < 0 then
    b = 0
  end
  local out = 0
  local bit = 1
  for _ = 0, 23 do
    if (a % 2) >= 1 or (b % 2) >= 1 then
      out = out + bit
    end
    a = math.floor(a / 2)
    b = math.floor(b / 2)
    bit = bit * 2
  end
  return out
end

local function btest(mask, bit)
  if Bit and Bit.btest then
    local ok, held = pcall(Bit.btest, mask, bit)
    if ok then
      return held == true
    end
  end
  mask = math.floor(tonumber(mask) or 0)
  bit = math.floor(tonumber(bit) or 0)
  if bit <= 0 then
    return false
  end
  return math.floor(mask / bit) % 2 >= 1
end




local function pad_mask()
  local mask = 0
  if not (Game and Game.IsDebugPadButtonPressed) then
    return mask
  end
  local function acc(ok, value)
    if ok and type(value) == "number" then
      mask = bor32(mask, value)
    end
  end
  acc(pcall(Game.IsDebugPadButtonPressed))
  return mask
end

local function entities()
  if not Game or not Game.GetEntities then
    return nil
  end
  local ok, tbl = pcall(Game.GetEntities)
  if ok and type(tbl) == "table" then
    return tbl
  end
  return nil
end

local function charclass_of(name)
  local tbl = entities()
  if not tbl or type(name) ~= "string" then
    return nil
  end
  return tbl[name]
end

local function current_scenario()
  if CurrentScenarioID then
    return CurrentScenarioID
  end
  if Game and Game.GetScenarioID then
    local ok, id = pcall(Game.GetScenarioID)
    if ok and type(id) == "string" then
      return id
    end
  end
  return nil
end

local function player_section()
  if Game and Game.GetPlayerBlackboardSectionName then
    local ok, ps = pcall(Game.GetPlayerBlackboardSectionName)
    if ok and type(ps) == "string" and ps ~= "" then
      return ps
    end
  end
  return nil
end

local function is_station_usable(name)
  if type(name) ~= "string" then
    return false
  end
  local cc = charclass_of(name)
  if cc == "savestation" or cc == "accesspoint" or cc == "maproom" then
    return true
  end
  local low = string.lower(name)
  return string.find(low, "savestation", 1, true) ~= nil
    or string.find(low, "mapstation", 1, true) ~= nil
    or string.find(low, "accesspoint", 1, true) ~= nil
    or string.find(low, "maproom", 1, true) ~= nil
end

local function resolve_save_platform(usable_name)
  local tbl = entities()
  if not tbl then
    return nil
  end
  local prefixed = nil
  for name, charclass in pairs(tbl) do
    if SAVE_PLATFORM_CHARCLASSES[charclass] then
      local ok, actor = pcall(Game.GetActor, name)
      if ok and actor ~= nil and actor.SMARTOBJECT ~= nil
        and actor.SMARTOBJECT.sUsableEntity == usable_name then
        return name
      end
      if prefixed == nil and string.sub(name, 1, string.len(usable_name)) == usable_name then
        prefixed = name
      end
    end
  end
  return prefixed
end

function ApStationWarp.LoadVisited()
  ApStationWarp.visited = ApStationWarp.visited or {}
  local ps = player_section()
  if not ps or not Blackboard or not Blackboard.GetProp then
    return
  end


  local blob = Blackboard.GetProp(ps, BB_KEY)
  if type(blob) == "string" then
    for token in string.gmatch(blob, "[^;]+") do
      if ApStationWarp.by_actor[token] then
        ApStationWarp.visited[token] = true
      end
    end
  end
  for _, entry in ipairs(ApStationWarp.stations or {}) do
    local usable = entry.scenario .. "|" .. entry.usable
    local plate = entry.scenario .. "|" .. entry.plate
    local stored = Blackboard.GetProp(ps, BB_USED_PREFIX .. usable)
    if stored == true or ApStationWarp.visited[usable] or ApStationWarp.visited[plate] then
      ApStationWarp.visited[usable] = true
      ApStationWarp.visited[plate] = true
    end
  end
end

function ApStationWarp.SaveVisited()
  local ps = player_section()
  if not ps or not Blackboard or not Blackboard.SetProp then
    return
  end




  local saved = true
  for _, entry in ipairs(ApStationWarp.stations or {}) do
    local usable = entry.scenario .. "|" .. entry.usable
    local plate = entry.scenario .. "|" .. entry.plate
    if ApStationWarp.visited[usable] or ApStationWarp.visited[plate] then
      local ok = pcall(Blackboard.SetProp, ps, BB_USED_PREFIX .. usable, "b", true)
      saved = saved and ok
    end
  end
  if saved then
    pcall(Blackboard.SetProp, ps, BB_KEY, "s", "")
  end
end

local function remember(scenario, actor)
  if type(scenario) ~= "string" or scenario == "" then
    return
  end
  if type(actor) ~= "string" or actor == "" then
    return
  end
  local key = scenario .. "|" .. actor
  if ApStationWarp.visited[key] then
    return
  end
  ApStationWarp.visited[key] = true
  log("visited " .. key)
  ApStationWarp.SaveVisited()
end

function ApStationWarp.NoteUsable(usable_name)
  if not ApStationWarp.IsEnabled() then
    return
  end
  if type(usable_name) ~= "string" then
    return
  end
  local scenario = current_scenario()
  remember(scenario, usable_name)
  local plate = resolve_save_platform(usable_name)
  if not plate then
    for _, entry in ipairs(ApStationWarp.stations or {}) do
      if entry.usable == usable_name and (scenario == nil or entry.scenario == scenario) then
        plate = entry.plate
        break
      end
    end
  end
  if plate then
    remember(scenario, plate)
  else
    log("no plate for " .. usable_name)
  end
end

function ApStationWarp.StationUsed(entry)
  if entry == nil or type(entry.scenario) ~= "string" then
    return false
  end
  local visited = ApStationWarp.visited or {}
  if visited[entry.scenario .. "|" .. tostring(entry.plate)]
    or visited[entry.scenario .. "|" .. tostring(entry.usable)] then
    return true
  end
  local ps = player_section()
  if ps and Blackboard and Blackboard.GetProp then
    local start_point = Blackboard.GetProp(ps, "StartPoint")
    local scenario = Blackboard.GetProp(ps, "ScenarioID") or current_scenario()
    if scenario == entry.scenario
      and (start_point == entry.plate or start_point == entry.usable) then
      return true
    end
  end
  return false
end

function ApStationWarp.Requirement()
  local req = ""
  if Init ~= nil and type(Init.sStationWarpRequirement) == "string" then
    req = string.lower(Init.sStationWarpRequirement)
  end
  if req == "visible" then
    return "visible"
  end
  return "visited"
end

function ApStationWarp.Reach()
  local reach = ""
  if Init ~= nil and type(Init.sStationWarpReach) == "string" then
    reach = string.lower(Init.sStationWarpReach)
  end
  if reach == "local" then
    return "local"
  end

  return "global"
end

function ApStationWarp.ReachAllows(entry)
  if entry == nil or type(entry.scenario) ~= "string" or entry.scenario == "" then
    return false
  end
  if ApStationWarp.Reach() ~= "local" then
    return true
  end
  local cur = current_scenario()
  return type(cur) == "string" and cur ~= "" and entry.scenario == cur
end

function ApStationWarp.HasSpawn(entry)
  return entry ~= nil
    and type(entry.scenario) == "string" and entry.scenario ~= ""
    and type(entry.plate) == "string" and entry.plate ~= ""
end



function ApStationWarp.OfferWarp(entry)
  if not ApStationWarp.ReachAllows(entry) then
    return false
  end
  if not ApStationWarp.HasSpawn(entry) then
    return false
  end
  if ApStationWarp.Requirement() == "visible" then
    return true
  end
  return ApStationWarp.StationUsed(entry) == true
end

function ApStationWarp.SyncSpawn()
  if not ApStationWarp.IsEnabled() then
    return
  end
  local ps = player_section()
  if not ps or not Blackboard or not Blackboard.GetProp then
    return
  end
  local start_point = Blackboard.GetProp(ps, "StartPoint")
  if type(start_point) ~= "string" or start_point == "" then
    return
  end
  local scenario = Blackboard.GetProp(ps, "ScenarioID") or current_scenario()
  if ApStationWarp.seen_start == start_point and ApStationWarp.seen_scenario == scenario then
    return
  end
  ApStationWarp.seen_start = start_point
  ApStationWarp.seen_scenario = scenario
  local entry = ApStationWarp.by_actor[tostring(scenario) .. "|" .. start_point]
  if entry then
    remember(entry.scenario, entry.plate)
    remember(entry.scenario, entry.usable)
  end
end

function ApStationWarp.WarpTo(entry)
  if ApStationWarp._warp_transition then
    return false
  end
  if not ApStationWarp.OfferWarp(entry) then
    log("warp refused")
    return false
  end
  if not Game or type(Game.AddGUISF) ~= "function"
    or not GUI or type(GUI.GetDisplayObject) ~= "function"
    or type(GUI.DispatchEvent) ~= "function" then
    log("warp refused: cannot close pause menu")
    return false
  end


  ApStationWarp._warp_transition = true
  ApStationWarp._depart_entry = entry
  ApStationWarp._depart_ticks = 0
  ApStationWarp._hold_map = 0
  ApStationWarp._b_lock_ticks = 0
  set_popup_input_blocked(false)
  if GUI and GUI.FlushInput then
    pcall(GUI.FlushInput)
  end
  local ok, closed = pcall(ApStationWarp.ClosePauseMenu)
  if not ok or not closed then
    ApStationWarp._warp_transition = false
    ApStationWarp._depart_entry = nil
    log("pause-menu close failed: " .. tostring(closed))
    return false
  end

  Game.AddGUISF(0, "ApStationWarp.FinishWarp", "")
  return true
end

function ApStationWarp_OnAccept()
  if ApStationWarp.HideBox then
    ApStationWarp.HideBox()
  end


  local entry = ApStationWarp.pending
  if entry ~= nil and not ApStationWarp.OfferWarp(entry) then
    entry = nil
  end
  ApStationWarp._warp_entry = entry
  ApStationWarp.pending = nil
  ApStationWarp.prompt_open = false


  ApStationWarp._hold_map = 30
  if ApStationWarp.HoldMapOpen then
    ApStationWarp.HoldMapOpen()
  end
  if not ApStationWarp.HideNativePopup("hud_ok") then
    ApStationWarp._warp_entry = nil
    set_popup_input_blocked(false)
    if entry ~= nil then
      ApStationWarp.WarpTo(entry)
    end
  end
end

function ApStationWarp_OnDecline()
  if ApStationWarp.HideBox then
    ApStationWarp.HideBox()
  end
  if not ApStationWarp.HideNativePopup("hud_back") then
    set_popup_input_blocked(false)
  end
  ApStationWarp.prompt_open = false
  ApStationWarp.pending = nil
  ApStationWarp._warp_entry = nil
  ApStationWarp._hold_map = 30
  ApStationWarp.HoldMapOpen()
  log("warp cancelled")
end

local function display_object(path)
  if not GUI or not GUI.GetDisplayObject then
    return nil
  end
  local ok, obj = pcall(GUI.GetDisplayObject, path)
  if ok then
    return obj
  end
  return nil
end

local function getter(obj, name)
  if obj == nil then
    return nil
  end
  local ok, fn = pcall(function() return obj["_" .. name .. "_GetterFunction"] end)
  if not ok or type(fn) ~= "function" then
    return nil
  end
  local ok_value, value = pcall(fn, obj)
  if ok_value then
    return value
  end
  return nil
end

local function map_root()
  return display_object("IngameMenuRoot.mapmenucomposition")
end

local function flag_on(obj, name)
  local value = getter(obj, name)
  return value == true or value == 1
end

local function map_open()
  local root = map_root()
  if root == nil then
    return false
  end






  return flag_on(root, "Enabled") and flag_on(root, "Visible")
end

function ApStationWarp.ClosePauseMenu()

  if not map_open() then
    return true
  end
  local menu = display_object("IngameMenuRoot")
  if menu == nil then
    return false
  end
  if not GUI or type(GUI.DispatchEvent) ~= "function" then
    return false
  end

  GUI.DispatchEvent(menu, "Start", {})
  return true
end

function ApStationWarp.HoldMapOpen()
  if ApStationWarp._warp_transition then
    return
  end
  if not (GUI and GUI.SetProperties) then
    return
  end
  local root = map_root()
  if root then
    pcall(GUI.SetProperties, root, { Enabled = true, Visible = true })
  end
  local menu = display_object("IngameMenuRoot")
  if menu then
    pcall(GUI.SetProperties, menu, { Enabled = true, Visible = true })
  end
end

function ApStationWarp.FinishWarp()
  local entry = ApStationWarp._depart_entry
  if not ApStationWarp._warp_transition or entry == nil then
    return
  end
  ApStationWarp._depart_ticks = (ApStationWarp._depart_ticks or 0) + 1
  local map_active = map_open()
  local paused, mode
  local closing = map_active
  if Game and type(Game.IsGamePaused) == "function" then
    local ok, result = pcall(Game.IsGamePaused)
    paused = result
    closing = closing or not ok or result
  end
  if Game and type(Game.GetCurrentGameModeID) == "function" then
    local ok, result = pcall(Game.GetCurrentGameModeID)
    mode = result
    closing = closing or not ok or result ~= "INGAME"
  end
  if closing then
    if ApStationWarp._depart_ticks < 120 then
      Game.AddGUISF(0, "ApStationWarp.FinishWarp", "")
    else
      ApStationWarp._depart_entry = nil
      ApStationWarp._warp_transition = false
      log(string.format("warp cancelled: pause map did not close (map=%s, paused=%s, mode=%s)",
        tostring(map_active), tostring(paused), tostring(mode)))
    end
    return
  end
  ApStationWarp._depart_entry = nil
  ApStationWarp.seen_start = nil
  ApStationWarp.seen_scenario = nil
  log(string.format("warp %s / %s / %s", entry.scenario, entry.plate, entry.area))
  local ok, err = pcall(Game.LoadScenario, ApStationWarp.level_id, entry.scenario, entry.plate, "", 1)
  -- The native check matches the request Dread just queued, before arrival.
  if ok and err ~= false and OdrMap and OdrMap.SuppressStationFanfare then
    pcall(OdrMap.SuppressStationFanfare, entry.scenario, entry.plate)
  end
  if not ok then
    ApStationWarp._warp_transition = false
    log("LoadScenario failed: " .. tostring(err))
  end
end

local function text_of(obj)
  if obj == nil then
    return nil
  end


  local value = getter(obj, "Text")
  if type(value) == "string" and value ~= "" then
    return value
  end
  if GUI and GUI.GetLabelText then
    local ok, got = pcall(GUI.GetLabelText, obj)
    if ok and type(got) == "string" and got ~= "" then
      return got
    end
  end
  return nil
end

local function update_warp_hint(show_warp)
  local original = ApStationWarp._highlight_hint
  if (not show_warp and original == nil) or not (GUI and GUI.SetLabelText) then
    return
  end
  local label = display_object(HIGHLIGHT_LABEL)
  if label == nil then
    return
  end
  local visible = flag_on(label, "Visible")
  local current = visible and text_of(label) or nil
  local showing_warp = current == WARP_HINT or (current ~= nil and current == ApStationWarp._warp_hint_text)
  if show_warp then
    if visible and not showing_warp and (current ~= nil or original == nil) then
      if pcall(GUI.SetLabelText, label, WARP_HINT) then
        -- A getter may return the resolved text. Restore the key so the original
        -- button and translated caption also come from the text bank.
        ApStationWarp._highlight_hint = current and current:sub(1, 1) == "#" and current or HIGHLIGHT_HINT
        ApStationWarp._warp_hint_text = text_of(label)
      end
    end
    return
  end

  if current == nil or showing_warp then
    if not pcall(GUI.SetLabelText, label, original) then
      return
    end
  end
  ApStationWarp._highlight_hint = nil
  ApStationWarp._warp_hint_text = nil
end

local function play_ui_sound(name)
  if not name or not Game then
    return
  end
  local path = name
  if string.sub(path, 1, 7) ~= "system/" then
    path = "system/snd/presets/hud/" .. path
  end


  if Game.PlayGUISound then
    local ok = pcall(Game.PlayGUISound, path, 1, 1, false, 1)
    if ok then
      return
    end
  end
  if Game.PlayPresetSound then
    pcall(Game.PlayPresetSound, path)
  end
end





local POPUP_FRAMES = 15

local B_LOCK_TICKS = 63
local POPUP_OPEN_X = { { 0, 0.01 }, { 7, 0.999 }, { POPUP_FRAMES, 0.999 } }
local POPUP_OPEN_Y = { { 0, 0.01 }, { 7, 0.01 }, { POPUP_FRAMES, 0.999 } }
local POPUP_CLOSE_X = { { 0, 0.999 }, { 8, 0.999 }, { POPUP_FRAMES, 0.01 } }
local POPUP_CLOSE_Y = { { 0, 0.999 }, { 7, 0.01 }, { POPUP_FRAMES, 0.01 } }
local POPUP_BG_OPEN = {
  R = { { 0, 1 }, { 7, 1 }, { 8, 0 }, { 11, 0 }, { 14, 1 }, { POPUP_FRAMES, 0.02745 } },
  G = { { 0, 1 }, { 7, 1 }, { 8, 0 }, { 11, 0 }, { 14, 1 }, { POPUP_FRAMES, 0.09020 } },
  B = { { 0, 1 }, { 7, 1 }, { 8, 0 }, { 11, 0 }, { 14, 1 }, { POPUP_FRAMES, 0.13333 } },
  A = { { 0, 1 }, { 7, 1 }, { 8, 0.8 }, { 11, 0.16863 }, { 14, 1 }, { POPUP_FRAMES, 0.90196 } },
}
local POPUP_BG_CLOSE = {
  R = { { 0, 0.02745 }, { 1, 0 }, { 2, 1 }, { 7, 0 }, { 8, 1 }, { POPUP_FRAMES, 1 } },
  G = { { 0, 0.09020 }, { 1, 0 }, { 2, 1 }, { 7, 0 }, { 8, 1 }, { POPUP_FRAMES, 1 } },
  B = { { 0, 0.13333 }, { 1, 0 }, { 2, 1 }, { 7, 0 }, { 8, 1 }, { POPUP_FRAMES, 1 } },
  A = { { 0, 0.90196 }, { 1, 0.16863 }, { 2, 1 }, { 7, 0.8 }, { 8, 1 }, { POPUP_FRAMES, 1 } },
}

local function popup_lerp(keys, frame)
  if frame <= keys[1][1] then
    return keys[1][2]
  end
  local i = 2
  while i <= #keys do
    local f0, v0 = keys[i - 1][1], keys[i - 1][2]
    local f1, v1 = keys[i][1], keys[i][2]
    if frame <= f1 then
      if f1 == f0 then
        return v1
      end
      local t = (frame - f0) / (f1 - f0)
      return v0 + (v1 - v0) * t
    end
    i = i + 1
  end
  return keys[#keys][2]
end

local function popup_obj(path)
  return display_object(path)
end






local SAVE_POPUP_TEXT = "Save your progress?|Hold "
  .. string.char(225, 160, 134)
  .. " and "
  .. string.char(225, 160, 135)
  .. " while selecting {c6}Cancel{c0}|to warp to the starting location."

local function set_popup_label(path, text, white)
  local obj = popup_obj(path)
  if obj == nil or not (GUI and GUI.SetProperties) then
    return
  end
  if GUI.SetLabelText then
    pcall(GUI.SetLabelText, obj, text)
  end
  local props = { Visible = true, Enabled = true, ColorA = 1 }
  if white then
    props.ColorR = 1
    props.ColorG = 1
    props.ColorB = 1
  end
  pcall(GUI.SetProperties, obj, props)
end

local function restore_popup_text()
  if not (GUI and GUI.SetProperties) then
    return
  end
  set_popup_label("popupcomposition.Panel.MessageText", SAVE_POPUP_TEXT, true)
  set_popup_label("popupcomposition.Panel.PressAText", "#GUI_GENERAL_LABEL_ACCEPT", false)
  set_popup_label("popupcomposition.Panel.Option1Text", "#GUI_GENERAL_LABEL_CANCEL", false)
  local panel = popup_obj("popupcomposition.Panel")
  if panel then
    pcall(GUI.SetProperties, panel, { ScaleX = 0.999, ScaleY = 0.999, ColorA = 1 })
  end
  local back = popup_obj("popupcomposition.Panel.MessageBackground")
  if back then
    pcall(GUI.SetProperties, back, {
      ColorR = 0.02745,
      ColorG = 0.09020,
      ColorB = 0.13333,
      ColorA = 0.90196,
    })
  end
end

function ApStationWarp.ApplyPopupFrame(kind, frame)
  if not (GUI and GUI.SetProperties) then
    return
  end
  local opening = kind ~= "close"
  local sx = popup_lerp(opening and POPUP_OPEN_X or POPUP_CLOSE_X, frame)
  local sy = popup_lerp(opening and POPUP_OPEN_Y or POPUP_CLOSE_Y, frame)
  local bg = opening and POPUP_BG_OPEN or POPUP_BG_CLOSE
  local panel = popup_obj("popupcomposition.Panel")
  if panel then
    pcall(GUI.SetProperties, panel, { ScaleX = sx, ScaleY = sy, ColorA = 1 })
  end
  local back = popup_obj("popupcomposition.Panel.MessageBackground")
  if back then
    pcall(GUI.SetProperties, back, {
      ColorR = popup_lerp(bg.R, frame),
      ColorG = popup_lerp(bg.G, frame),
      ColorB = popup_lerp(bg.B, frame),
      ColorA = popup_lerp(bg.A, frame),
    })
  end
  local show_text = opening and frame >= POPUP_FRAMES
  local show_cancel = show_text and not ApStationWarp._popup_ok
  for _, path in ipairs({
    "popupcomposition.Panel.MessageText",
    "popupcomposition.Panel.PressAText",
  }) do
    local label = popup_obj(path)
    if label then
      pcall(GUI.SetProperties, label, { Visible = show_text, Enabled = show_text })
    end
  end
  local cancel = popup_obj("popupcomposition.Panel.Option1Text")
  if cancel then
    pcall(GUI.SetProperties, cancel, { Visible = show_cancel, Enabled = show_cancel })
  end
  local opt2 = popup_obj("popupcomposition.Panel.Option2Text")
  if opt2 then
    pcall(GUI.SetProperties, opt2, { Visible = false, Enabled = false })
  end
end

function ApStationWarp.AdvancePopupAnim()
  local anim = ApStationWarp._anim
  if anim == nil then
    return
  end



  anim.acc = (anim.acc or 0) + 1
  if anim.acc < 1.5 then
    return
  end
  anim.acc = anim.acc - 1.5
  anim.frame = anim.frame + 1
  if anim.frame > POPUP_FRAMES then
    anim.frame = POPUP_FRAMES
  end
  ApStationWarp.ApplyPopupFrame(anim.kind, anim.frame)
  if anim.frame < POPUP_FRAMES then
    return
  end
  ApStationWarp._anim = nil
  if anim.kind == "close" then
    local entry = ApStationWarp._warp_entry
    ApStationWarp._warp_entry = nil
    ApStationWarp.ForceHideNativePopup()
    if entry ~= nil then
      ApStationWarp.WarpTo(entry)
    end
  end
end

function ApStationWarp.ShowNativePopup(text)
  if not (GUI and GUI.SetProperties and GUI.SetLabelText) then
    return false
  end
  local msg = display_object("popupcomposition.Panel.MessageText")
  local pop = display_object("popupcomposition")
  if msg == nil or pop == nil then
    return false
  end
  pcall(GUI.SetProperties, msg, { Visible = false })
  pcall(GUI.SetLabelText, msg, text)
  local press = display_object("popupcomposition.Panel.PressAText")
  if press then
    pcall(GUI.SetProperties, press, { Visible = false })


    pcall(GUI.SetLabelText, press, ApStationWarp._popup_ok and "#GUI_AP_STATION_OK" or "#GUI_GENERAL_LABEL_ACCEPT")
  end
  local cancel = display_object("popupcomposition.Panel.Option1Text")
  if cancel and not ApStationWarp._popup_ok then
    pcall(GUI.SetLabelText, cancel, "#GUI_GENERAL_LABEL_CANCEL")
  end
  local opt2 = display_object("popupcomposition.Panel.Option2Text")
  if opt2 then
    pcall(GUI.SetProperties, opt2, { Visible = false, Enabled = false })
  end
  pcall(GUI.SetProperties, pop, { Enabled = true, Visible = true, Depth = 50 })


  ApStationWarp._owns_popup = true
  ApStationWarp._popup_closing = 0
  ApStationWarp._anim = { kind = "open", frame = 0 }
  ApStationWarp.ApplyPopupFrame("open", 0)
  play_ui_sound("hud_bigwindow_open")
  return true
end

function ApStationWarp.HideNativePopup(sound_name)
  if not ApStationWarp._owns_popup then
    return false
  end
  local pop = display_object("popupcomposition")
  if pop == nil or not (GUI and GUI.SetProperties) then
    ApStationWarp._anim = nil
    ApStationWarp.ForceHideNativePopup()
    return false
  end
  pcall(GUI.SetProperties, pop, { Enabled = true, Visible = true, Depth = 50 })
  ApStationWarp._popup_closing = 0
  ApStationWarp._anim = { kind = "close", frame = 0 }

  ApStationWarp._b_lock_ticks = B_LOCK_TICKS
  ApStationWarp.ApplyPopupFrame("close", 0)
  play_ui_sound("hud_bigwindow_close")
  play_ui_sound(sound_name)
  return true
end

function ApStationWarp.ForceHideNativePopup()
  if ApStationWarp._anim ~= nil then
    return
  end
  if not ApStationWarp._owns_popup then
    return
  end
  local pop = display_object("popupcomposition")
  if pop and GUI and GUI.SetProperties then
    pcall(GUI.SetProperties, pop, { Enabled = false, Visible = false })
  end
  ApStationWarp._popup_closing = 0
  ApStationWarp._owns_popup = false
  set_popup_input_blocked(false)
  restore_popup_text()
end

local function object_enabled(obj)
  if obj == nil or type(obj._Enabled_GetterFunction) ~= "function" then
    return false
  end
  local ok, value = pcall(function()
    return obj:_Enabled_GetterFunction()
  end)
  return ok and value == true
end

function ApStationWarp.HideBox()
  local panel = ApStationWarp._box_panel
  if panel and panel.SetProperties then
    pcall(function()
      panel:SetProperties({ Visible = false, Enabled = false })
    end)
  end
  local box = ApStationWarp._box
  if box and box.Hide then
    pcall(function()
      box:Hide()
    end)
  end


  if box and box.root and GUI and GUI.SetProperties then
    pcall(GUI.SetProperties, box.root, { Enabled = false, Visible = false })
    if box.main then
      pcall(GUI.SetProperties, box.main, { Enabled = false, Visible = false })
    end
  end
end

function ApStationWarp.ShowBox(text)
  if type(GUILib) ~= "table" or not GUI then
    return false, "no-guilib"
  end
  if ApStationWarp._box_panel == nil then
    local parent = display_object("IngameMenuRoot")
    local ok, ui = pcall(GUILib, "ApStationWarpBox", parent)
    if not ok or ui == nil then
      return false, ui
    end
    local ok_panel, panel = pcall(function()
      return ui:AddPanel("Box", {
        X = "0.27",
        Y = "0.36",
        SizeX = "0.46",
        SizeY = "0.18",
        Enabled = true,
        Visible = false,
      })
    end)
    if not ok_panel or panel == nil then
      return false, panel
    end
    panel:AddLabel("Prompt", text, {
      X = "0.02",
      Y = "0.02",
      SizeX = "0.42",
      SizeY = "0.08",
      Font = "digital_hefty",
      TextAlignment = "Centered",
      TextVerticalAlignment = "Centered",
      ScaleX = "0.62",
      ScaleY = "0.62",
      Enabled = true,
      Visible = true,
    })
    panel:AddLabel("Hint", "A  Accept      B  Cancel", {
      X = "0.02",
      Y = "0.09",
      SizeX = "0.42",
      SizeY = "0.05",
      Font = "digital_hefty",
      TextAlignment = "Centered",
      TextVerticalAlignment = "Centered",
      ScaleX = "0.48",
      ScaleY = "0.48",
      Enabled = true,
      Visible = true,
    })
    pcall(function() ui:Show() end)
    ApStationWarp._box = ui
    ApStationWarp._box_panel = panel
  else
    local prompt = ApStationWarp._box_panel:Get("Prompt")
    if prompt and prompt.SetText then
      pcall(function() prompt:SetText(text) end)
    end
    if ApStationWarp._box and ApStationWarp._box.Show then
      pcall(function() ApStationWarp._box:Show() end)
    end
  end
  pcall(function()
    ApStationWarp._box_panel:SetProperties({ Visible = true, Enabled = true })
  end)
  return true, "shown"
end

local function open_prompt(entry)
  if not ApStationWarp.ReachAllows(entry) then
    log("reach reject " .. tostring(entry and entry.scenario))
    return
  end
  local offer = ApStationWarp.OfferWarp(entry)
  ApStationWarp._popup_ok = not offer
  local text
  if offer then
    local noun = KIND_NOUN[entry.kind] or "station"
    text = "Warp to this " .. noun .. "?"
    ApStationWarp.pending = entry
  else
    text = "You haven't saved here yet"
    ApStationWarp.pending = nil
  end
  ApStationWarp.prompt_open = true
  if ApStationWarp.HideBox then
    ApStationWarp.HideBox()
  end
  if GUI and GUI.FlushInput then
    pcall(GUI.FlushInput)
  end
  local shown, err = ApStationWarp.ShowNativePopup(text)
  if not shown then
    shown, err = ApStationWarp.ShowBox(text)
  end
  if not shown then
    ApStationWarp.prompt_open = false
    ApStationWarp.pending = nil
    ApStationWarp.HideBox()
    log("prompt box failed: " .. tostring(err))
    return
  end
  set_popup_input_blocked(true)
  log(string.format(
    "prompt %s %s",
    tostring(entry.area),
    tostring(entry.scenario)
  ))
end

local function highlighted_station()
  if not OdrMap or type(OdrMap.GetHighlightedMapIcon) ~= "function" then
    return nil
  end
  local ok, supported, scenario, actor = pcall(OdrMap.GetHighlightedMapIcon)
  if not ok or supported ~= true or type(scenario) ~= "string" or type(actor) ~= "string" then
    return nil
  end
  -- The index also holds spawn platforms for tracking visits. Only the
  -- highlighted map actor in the displayed region is a warp selection.
  local entry = ApStationWarp.by_actor[scenario .. "|" .. actor]
  if entry and entry.usable == actor and ApStationWarp.ReachAllows(entry) then
    return entry
  end
  return nil
end

function ApStationWarp.Tick()
  if ApStationWarp._warp_transition or not ApStationWarp.IsEnabled() then
    set_popup_input_blocked(false)
    update_warp_hint(false)
    return
  end


  ApStationWarp._boot_ticks = (ApStationWarp._boot_ticks or 0) + 1
  if ApStationWarp._boot_ticks < 90 then
    return
  end
  local b_lock = (ApStationWarp._b_lock_ticks or 0) > 0
  if b_lock then
    ApStationWarp._b_lock_ticks = ApStationWarp._b_lock_ticks - 1
  end
  if ApStationWarp.AdvancePopupAnim then
    ApStationWarp.AdvancePopupAnim()
  end
  if ApStationWarp._warp_transition then
    update_warp_hint(false)
    return
  end
  pcall(ApStationWarp.SyncSpawn)

  local open = false
  local ok_open, result = pcall(map_open)
  if ok_open then
    open = result and true or false
  end
  if not open and (ApStationWarp.prompt_open or (ApStationWarp._hold_map or 0) > 0) then
    ApStationWarp.HoldMapOpen()
    local ok_again, opened = pcall(map_open)
    if ok_again and opened then
      open = true
    end
  end
  if not open then
    if ApStationWarp.prompt_open or ApStationWarp._anim ~= nil then



      ApStationWarp.HoldMapOpen()
      open = true
    else
      update_warp_hint(false)


      if b_lock and (btest(pad_mask(), 2) or inputs("B")) then
        if GUI and GUI.FlushInput then
          pcall(GUI.FlushInput)
        end
        ApStationWarp.HoldMapOpen()
        ApStationWarp.b_was = true
        ApStationWarp._status = "b-lock"
        return
      end



      if ApStationWarp._owns_popup and ApStationWarp.ForceHideNativePopup then
        ApStationWarp.ForceHideNativePopup()
      end
      ApStationWarp.a_was = false
      ApStationWarp.b_was = false
      ApStationWarp.y_was = false
      ApStationWarp._status = "map-closed"
      return
    end
  end
  if (ApStationWarp._hold_map or 0) > 0 then
    ApStationWarp._hold_map = ApStationWarp._hold_map - 1
    ApStationWarp.HoldMapOpen()
  end

  if ApStationWarp.prompt_open then

    local pop = display_object("popupcomposition")
    if pop and ApStationWarp._owns_popup and GUI and GUI.SetProperties then
      pcall(GUI.SetProperties, pop, { Enabled = true, Visible = true, Depth = 50 })
    end
  elseif (ApStationWarp._popup_closing or 0) > 0 then
    ApStationWarp._popup_closing = ApStationWarp._popup_closing - 1
    if ApStationWarp._popup_closing <= 0 and ApStationWarp.ForceHideNativePopup then
      ApStationWarp.ForceHideNativePopup()
    end
  end
  local box = ApStationWarp._box
  if not ApStationWarp.prompt_open and box and (object_enabled(box.root) or object_enabled(box.main)) then
    ApStationWarp.HideBox()
  end
  local entry
  if not ApStationWarp.prompt_open and ApStationWarp._anim == nil then
    entry = highlighted_station()
    update_warp_hint(entry ~= nil and ApStationWarp.OfferWarp(entry))
  end
  ApStationWarp._status = entry and ("highlight " .. entry.usable) or "map-open"
  local mask = pad_mask()
  local a_down = btest(mask, 1) or inputs("A")
  local b_down = btest(mask, 2) or inputs("B")

  local y_down = btest(mask, 8) or inputs("Y") or inputs("SQUARE")
  local a_pressed = a_down and not ApStationWarp.a_was
  local b_pressed = b_down and not ApStationWarp.b_was
  local y_pressed = y_down and not ApStationWarp.y_was
  ApStationWarp.a_was = a_down
  ApStationWarp.b_was = b_down
  ApStationWarp.y_was = y_down
  local closing = ApStationWarp._anim ~= nil and ApStationWarp._anim.kind == "close"
  if closing then


    if GUI and GUI.FlushInput then
      pcall(GUI.FlushInput)
    end
    ApStationWarp.HoldMapOpen()
    ApStationWarp._status = "popup-closing"
    return
  end
  if b_lock and b_down then

    if GUI and GUI.FlushInput then
      pcall(GUI.FlushInput)
    end
    ApStationWarp.HoldMapOpen()
    ApStationWarp.b_was = true
    ApStationWarp._status = "b-lock"
    return
  end
  if ApStationWarp.prompt_open then

    if GUI and GUI.FlushInput then
      pcall(GUI.FlushInput)
    end
    ApStationWarp.HoldMapOpen()
    ApStationWarp._status = "prompt-up"
    if b_pressed then
      ApStationWarp_OnDecline()
      ApStationWarp._status = "cancelled"
      return
    end
    if a_pressed then
      ApStationWarp_OnAccept()
      ApStationWarp._status = "accepted"
    end
    return
  end




  local map_visible = false
  local ok_visible, visible_now = pcall(map_open)
  if ok_visible then
    map_visible = visible_now and true or false
  end
  if not map_visible or not y_pressed or entry == nil then
    if y_pressed and map_visible then
      ApStationWarp._status = "y-idle"
    end
    return
  end
  if GUI and GUI.FlushInput then
    pcall(GUI.FlushInput)
  end
  ApStationWarp._status = "prompt " .. tostring(entry.area)
  open_prompt(entry)
end

function ApStationWarp.GuiTick()
  pcall(ApStationWarp.Tick)
  if ApStationWarp.IsEnabled() and Game and Game.AddGUISF then
    Game.AddGUISF(0, "ApStationWarp.GuiTick", "")
  end
end

function ApStationWarp.Install()
  if not ApStationWarp.IsEnabled() then
    log("Install skipped (station map warp off)")
    return
  end
  build_index()
  ApStationWarp.LoadVisited()
  log("modes " .. ApStationWarp.Requirement() .. " / " .. ApStationWarp.Reach())

  if ApStationWarp.did_install then
    pcall(ApStationWarp.SyncSpawn)
    if not ApStationWarp._gui_bound and Game and Game.AddGUISF then
      ApStationWarp._gui_bound = true
      Game.AddGUISF(0, "ApStationWarp.GuiTick", "")
    end
    return
  end
  if not Scenario or type(Scenario.CheckDebugInputs) ~= "function" then
    log("Install deferred")
    if Game and Game.AddSF then
      Game.AddSF(0.25, "ApStationWarp.Install", "")
    end
    return
  end

  ApStationWarp.did_install = true
  if not ApStationWarp._gui_bound and Game and Game.AddGUISF then
    ApStationWarp._gui_bound = true
    Game.AddGUISF(0, "ApStationWarp.GuiTick", "")
  end

  local orig_debug = Scenario.CheckDebugInputs
  Scenario.CheckDebugInputs = function(...)
    pcall(ApStationWarp.Tick)
    return orig_debug(...)
  end

  if type(Scenario.CheckWarpToStart) == "function" then
    local orig_warp = Scenario.CheckWarpToStart
    Scenario.CheckWarpToStart = function(actor)
      local name = nil
      if actor ~= nil then
        name = actor.sName or actor
      end
      if type(name) == "string" and is_station_usable(name) then
        pcall(ApStationWarp.NoteUsable, name)
      end
      return orig_warp(actor)
    end
  else
    log("WARN: Scenario.CheckWarpToStart missing")
  end

  if type(Scenario.OnLoadScenarioFinished) == "function" then
    local orig_onload = Scenario.OnLoadScenarioFinished
    Scenario.OnLoadScenarioFinished = function(...)
      ApStationWarp._anim = nil
      set_popup_input_blocked(false)
      ApStationWarp.ForceHideNativePopup()
      ApStationWarp.HideBox()
      local result = orig_onload(...)
      ApStationWarp.prompt_open = false
      ApStationWarp._warp_transition = false
      ApStationWarp._warp_entry = nil
      ApStationWarp._hold_map = 0
      ApStationWarp._b_lock_ticks = 0
      ApStationWarp._depart_entry = nil
      ApStationWarp.pending = nil
      ApStationWarp.a_was = false
      ApStationWarp.b_was = false
      ApStationWarp.y_was = false
      ApStationWarp.seen_start = nil
      ApStationWarp.seen_scenario = nil
      pcall(ApStationWarp.LoadVisited)
      pcall(ApStationWarp.SyncSpawn)
      return result
    end
  end

  pcall(ApStationWarp.SyncSpawn)
  log("Install complete (pause map Y on a highlighted station)")
end

if ApStationWarp.IsEnabled() and not ApStationWarp._gui_bound and Game and Game.AddGUISF then
  if not ApStationWarp.stations then
    build_index()
  end
  ApStationWarp._gui_bound = true
  Game.AddGUISF(0, "ApStationWarp.GuiTick", "")
end

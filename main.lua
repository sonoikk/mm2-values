print("Loading MM2 Helper...")

local function loadRemote(url, fallback)
	local ok, result = pcall(function()
		local sep = string.find(url, "?", 1, true) and "&" or "?"
		local code = game:HttpGet(url .. sep .. "t=" .. tostring(os.time()))
		local fn = loadstring(code)
		assert(type(fn) == "function", "Failed to compile script from: " .. url)
		return fn()
	end)

	if ok then
		return result
	end

	warn("MM2 Helper warning for " .. url .. ": " .. tostring(result))
	return fallback
end

local Values = loadRemote(
	"https://raw.githubusercontent.com/sonoikk/mm2-values/main/values.lua",
	{ Godlies = {}, Ancients = {}, Vintages = {} }
)

local Offers = loadRemote(
	"https://raw.githubusercontent.com/sonoikk/mm2-values/main/offers.lua",
	nil
)

local CreateGUI = loadRemote(
	"https://raw.githubusercontent.com/sonoikk/mm2-values/main/gui.lua",
	nil
)

if type(CreateGUI) == "function" then
	CreateGUI(Values, Offers)
	print("MM2 Helper Loaded!")
else
	warn("MM2 Helper failed: CreateGUI did not load.")
end

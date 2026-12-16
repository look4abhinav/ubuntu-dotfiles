-- Neovim configuration
require("settings")
require("autocmds")
require("keymaps")
require("plugins")

local local_config = vim.fn.expand("~/.config/ubuntu-setup/nvim.lua")
if vim.uv.fs_stat(local_config) then
	dofile(local_config)
end

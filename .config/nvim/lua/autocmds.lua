-- Autocmds
local augroup = vim.api.nvim_create_augroup("Config", { clear = true })

-- Save modified file buffers on focus loss without overriding forced discards
vim.api.nvim_create_autocmd("FocusLost", {
	group = augroup,
	callback = function()
		if
			vim.bo.buftype == ""
			and vim.bo.modifiable
			and vim.bo.modified
			and not vim.bo.readonly
			and vim.fn.expand("%") ~= ""
		then
			vim.cmd("silent update")
		end
	end,
})

-- Highlight yanked text briefly
vim.api.nvim_create_autocmd("TextYankPost", {
	group = augroup,
	callback = function()
		vim.hl.on_yank({ timeout = 150 })
	end,
})

-- Terminal buffers: hide line numbers
vim.api.nvim_create_autocmd("TermOpen", {
	group = augroup,
	callback = function()
		vim.opt_local.number = false
		vim.opt_local.relativenumber = false
	end,
})

-- Keep splits balanced after terminal resize
vim.api.nvim_create_autocmd("VimResized", {
	group = augroup,
	callback = function()
		vim.cmd("tabdo wincmd =")
	end,
})

-- Treesitter highlighting, indentation, and folding (nvim-treesitter main does not auto-start highlighting)
vim.api.nvim_create_autocmd("FileType", {
	group = augroup,
	pattern = { "python", "lua", "sh", "bash", "json", "yaml", "toml", "markdown" },
	callback = function(args)
		if not pcall(vim.treesitter.start, args.buf) then
			return
		end
		vim.bo[args.buf].indentexpr = "v:lua.require'nvim-treesitter'.indentexpr()"
		vim.wo[0][0].foldmethod = "expr"
		vim.wo[0][0].foldexpr = "v:lua.vim.treesitter.foldexpr()"
	end,
})

import sublime, sublime_plugin
import subprocess, os, re

def load_settings():
  global settings
  settings = sublime.load_settings('GitOpenChangedFiles.sublime-settings')

class GitOpenChangedFiles(sublime_plugin.TextCommand):
  def print_with_status(self, message):
    sublime.status_message(message)
    print(message)

  def print_with_error(self, error_message):
    sublime.error_message(error_message)
    print(error_message)

  def system_folder_seperator(self):
    if sublime.platform() == "windows":
      return "\\\\"
    else:
      return "/"

  # http://stackoverflow.com/questions/9877462/is-there-a-python-equivalent-to-the-which-command
  def which(self, program_name):
    path = os.getenv('PATH')
    for p in path.split(os.path.pathsep):
        p = os.path.join(p, program_name)
        if os.path.exists(p) and os.access(p, os.X_OK):
            return p

  def get_git_root(self, start, git_path):
    if not os.path.isdir(start):
      return None
    pr = subprocess.Popen([git_path, 'rev-parse', '--show-toplevel'], cwd=start, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    (root, error) = pr.communicate()
    if error or not root:
      return None
    return os.path.normpath(bytes.decode(root).strip())

  def run(self, edit):
    sublime.run_command('refresh_folder_list')

    if sublime.platform() == "windows":
      git_name = 'git.exe'
    else:
      git_name = 'git'

    git_path = self.which(git_name)

    if not git_path:
      self.print_with_error("git not found in PATH")
      return

    window = sublime.active_window()
    candidates = []
    active_view = window.active_view()
    if active_view is not None:
      active_file = active_view.file_name()
      if active_file and os.path.isdir(os.path.dirname(active_file)):
        candidates.append(os.path.dirname(active_file))
    candidates.extend(window.folders())

    compare_branch_to = settings.get('compare_branch_to', 'master...')

    pr = subprocess.Popen([git_path, 'diff', '--name-only', compare_branch_to], cwd=current_folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    (filenames, error) = pr.communicate()

    if error:
      self.print_with_error('Could not run git command. Ensure you have git properly installed: ' + str(error))
      return
    else:
      filenames_split = bytes.decode(filenames).splitlines()
      filename_pattern = re.compile("([^" + re.escape(self.system_folder_seperator()) + "]+$)")
      sorted_filenames = sorted(filenames_split, key=lambda fn: filename_pattern.findall(fn))

      for file_modified in sorted_filenames:
        filename = os.path.join(current_folder, file_modified)
        if os.path.isfile(filename):
          sublime.active_window().open_file(filename)

      self.print_with_status("Git: Opened files modified in branch")

load_settings()
